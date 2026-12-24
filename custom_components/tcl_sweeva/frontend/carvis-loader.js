// Register the full Carvis module after Home Assistant has initialized its frontend.
// This avoids early registration against a registry that may subsequently be replaced.
// Keep the direct modular resource URL identical for the optional Lovelace fallback.
(() => {
  if(window.__tclSweevaCarvisLoaderStarted)return;
  window.__tclSweevaCarvisLoaderStarted=true;
  let attempts=0;
  const load=()=>{
    const app=document.querySelector('home-assistant');
    if(app?.hass){
      import('/tcl_sweeva/static/carvis-test-card.js?v=0.14.0').catch(err=>console.warn('TCL Sweeva 6500: Carvis modülü yüklenemedi',err));
    }else if(++attempts<600){
      window.setTimeout(load,200);
    }
  };
  load();
})();
