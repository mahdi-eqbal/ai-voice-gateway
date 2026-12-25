function wav(samples){
 // Align the leading quiet region for the grammar decoder. Keep 100ms before threshold.
 const onset=samples.findIndex(v=>Math.abs(v)>100/32768)
 if(onset>4000)samples=samples.slice(onset-4000)
 const buf=new ArrayBuffer(44+2*samples.length),v=new DataView(buf)
 for(const [p,str] of [[0,'RIFF'],[8,'WAVEfmt '],[36,'data']])for(let i=0;i<str.length;i++)v.setUint8(p+i,str.charCodeAt(i))
 for(const [p,x] of [[4,buf.byteLength-8],[16,16],[24,16000],[28,32000],[40,buf.byteLength-44]])v.setUint32(p,x,true)
 for(const [p,x] of [[20,1],[22,1],[32,2],[34,16]])v.setUint16(p,x,true)
 samples.forEach((s,i)=>v.setInt16(44+2*i,Math.max(-1,Math.min(1,s))*32767,true))
 return new Blob([buf],{type:'audio/wav'})
}
