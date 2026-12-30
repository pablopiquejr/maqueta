const { contextBridge, ipcRenderer } = require('electron');
// Lo único que la página puede pedirle a la app. Con las cuentas en la nube, abrir Google en el navegador y saber si hay versión nueva; con el estudio dentro, dejar pasar al móvil.
const clean = p => p.catch(e => { throw new Error(String(e.message).replace(/^Error invoking remote method '\w+': (Error: )?/, '')); });
contextBridge.exposeInMainWorld('escritorio', process.argv.includes('--maqueta-nube') ? { google: url => clean(ipcRenderer.invoke('google', url)), nueva: told => { ipcRenderer.on('nueva', () => told()); void clean(ipcRenderer.invoke('hay-nueva')).then(yes => { if (yes) told(); }, () => {}); }, actualizar: () => clean(ipcRenderer.invoke('actualizar')) } : { red: on => clean(ipcRenderer.invoke('red', on)) });
