"""Read-only MQTT probe for the authenticated robot's AWS shadow."""
import asyncio
import json
import struct
import uuid
from datetime import datetime, timezone
from urllib.parse import quote


def field(s):
    b = s.encode(); return struct.pack('!H', len(b)) + b


def packet(kind, body):
    n = len(body); out = bytearray([kind])
    while True:
        digit = n % 128; n //= 128
        out.append(digit | (128 if n else 0))
        if not n: break
    return bytes(out) + body


def signed_url(cloud):
    from botocore.auth import SigV4QueryAuth
    from botocore.awsrequest import AWSRequest
    from botocore.credentials import Credentials
    signer = cloud._iot._request_signer
    c = signer._credentials.get_frozen_credentials()
    region = cloud._urls['cloud_region']
    host = 'a2qjkbbsk6qn2u-ats.iot.eu-central-1.amazonaws.com'
    if region != 'eu-central-1':
        raise ValueError('AWS endpoint region mismatch')
    req = AWSRequest(method='GET', url=f'https://{host}/mqtt')
    SigV4QueryAuth(Credentials(c.access_key, c.secret_key), 'iotdevicegateway', region, expires=60).add_auth(req)
    return req.url.replace('https://', 'wss://', 1) + ('&X-Amz-Security-Token=' + quote(c.token, safe='') if c.token else '')


async def listen(entity, write):
    import aiohttp
    cloud = entity.coordinator.cloud
    await cloud._ensure_tokens()
    url = await entity.hass.async_add_executor_job(signed_url, cloud)
    root = '$aws/things/' + entity.coordinator.robot.device_id + '/shadow/'
    topics = [root + x for x in ('update','update/accepted','update/rejected','update/delta','update/documents')]
    async with aiohttp.ClientSession() as session:
        async with session.ws_connect(url, protocols=('mqtt',), timeout=10) as ws:
            await ws.send_bytes(packet(0x10, field('MQTT') + bytes([4,2,0,30]) + field('carvis-probe-'+uuid.uuid4().hex)))
            buf = bytearray(); end = asyncio.get_running_loop().time()+120; ping = asyncio.get_running_loop().time()
            while asyncio.get_running_loop().time() < end:
                now = asyncio.get_running_loop().time()
                if now-ping > 15:
                    await ws.send_bytes(b'\xc0\x00'); ping=now
                try: msg = await ws.receive(timeout=5)
                except asyncio.TimeoutError: continue
                if msg.type != aiohttp.WSMsgType.BINARY:
                    if msg.type in (aiohttp.WSMsgType.CLOSE,aiohttp.WSMsgType.CLOSED,aiohttp.WSMsgType.ERROR): raise ConnectionError('MQTT websocket closed')
                    continue
                buf.extend(msg.data)
                while len(buf)>=2:
                    size=0; pos=1
                    while pos<len(buf) and pos<=4:
                        d=buf[pos]; size+=(d&127)*128**(pos-1); pos+=1
                        if not d&128: break
                    else: break
                    if len(buf)<pos+size: break
                    kind=buf[0]; body=bytes(buf[pos:pos+size]); del buf[:pos+size]
                    if kind>>4==2:
                        await write({'event':'connack','code':body[1]})
                        if body[1]: raise ConnectionError('MQTT CONNACK rejected')
                        await ws.send_bytes(packet(0x82,b'\x00\x01'+b''.join(field(t)+b'\x00' for t in topics)))
                    elif kind>>4==9:
                        await write({'event':'suback','topics':dict(zip(topics,body[2:]))})
                    elif kind>>4==3:
                        length=int.from_bytes(body[:2],'big'); topic=body[2:2+length].decode(); start=2+length
                        qos=(kind>>1)&3
                        if qos: start+=2
                        payload=body[start:].decode(errors='replace')
                        try: payload=json.loads(payload)
                        except ValueError: pass
                        await write({'event':'message','topic':topic,'payload':payload})
                        if qos==1: await ws.send_bytes(packet(0x40,body[start-2:start]))
            await ws.send_bytes(b'\xe0\x00')
