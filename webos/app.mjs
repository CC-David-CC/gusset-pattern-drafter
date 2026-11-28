import {mountBinaryStudio} from './binary-studio.mjs';

export function mount(host) {
  return mountBinaryStudio(host, {
    name:'Sewing Pattern Drafter', extension:'.pdraft', openExtensions:['.pdraft'],
    scopedStorage:true,
    fileExport:{label:'Save print file', title:'Save tiled print file', extension:'.html',
      mime:'text/html', take:'take_print_file'},
  });
}
