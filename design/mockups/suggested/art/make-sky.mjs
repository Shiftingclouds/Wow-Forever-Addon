// Original seamless night-sky textures: warped value noise, a colour ramp, and stars.
import { deflateSync } from 'node:zlib'; import { writeFileSync } from 'node:fs';
const out = process.argv[2];
const crcT = Array.from({length:256},(_,n)=>{let c=n;for(let k=0;k<8;k++)c=c&1?0xedb88320^(c>>>1):c>>>1;return c>>>0});
const crc = b=>{let c=~0;for(const x of b)c=crcT[(c^x)&255]^(c>>>8);return(~c)>>>0};
const chunk=(t,d)=>{const b=Buffer.concat([Buffer.from(t),d]),l=Buffer.alloc(4),e=Buffer.alloc(4);l.writeUInt32BE(d.length);e.writeUInt32BE(crc(b));return Buffer.concat([l,b,e])};
function png(w,h,rgb){const raw=Buffer.alloc((w*3+1)*h);for(let y=0;y<h;y++)rgb.copy(raw,y*(w*3+1)+1,y*w*3,(y+1)*w*3);const i=Buffer.alloc(13);i.writeUInt32BE(w);i.writeUInt32BE(h,4);i[8]=8;i[9]=2;return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',i),chunk('IDAT',deflateSync(raw,{level:9})),chunk('IEND',Buffer.alloc(0))])}
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
function noise(seed,px,py){const r=rng(seed),g=Float32Array.from({length:px*py},r);const f=t=>t*t*(3-2*t);return(u,v)=>{const x=u*px,y=v*py,a=Math.floor(x),b=Math.floor(y),q=f(x-a),w=f(y-b),G=(i,j)=>g[((j%py+py)%py)*px+((i%px+px)%px)];return(G(a,b)*(1-q)+G(a+1,b)*q)*(1-w)+(G(a,b+1)*(1-q)+G(a+1,b+1)*q)*w}}
const fbm=(seed,n)=>{const o=[1,2,4,8,16].map((k,i)=>[noise(seed+i*17,n*2*k,n*k),.5**(i+1)]);return(u,v)=>o.reduce((s,[f,a])=>s+f(u,v)*a,0)/.97};
function sky(name,{seed,ramp,lo,hi,stars,big,w=1024,h=512}){
  const A=fbm(seed,3),B=fbm(seed+101,2),C=fbm(seed+203,2),T=fbm(seed+307,2),px=Buffer.alloc(w*h*3),L=new Float32Array(w*h*3);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){const u=x/w,v=y/h,d=A(u+.22*(B(u,v)-.5),v+.4*(C(u,v)-.5));let t=Math.min(1,Math.max(0,(d-lo)/(hi-lo)));t=t*t*(3-2*t);const m=Math.min(1,Math.max(0,(T(u,v)-.35)/.3)),p=(y*w+x)*3;
    for(let c=0;c<3;c++){const cloud=ramp[1][c]*(1-m)+ramp[2][c]*m;L[p+c]=ramp[0][c]*(1-t)+cloud*t}}
  const r=rng(seed+9),dot=(x,y,a,col)=>{x=(x+w)%w;y=(y+h)%h;const p=(y*w+x)*3;for(let c=0;c<3;c++)L[p+c]+=(col[c]-L[p+c])*a};
  const cols=[[214,220,255],[190,170,255],[255,236,196]];
  for(let i=0;i<stars;i++){const x=r()*w|0,y=r()*h|0,a=.15+.6*r()**2,c=cols[r()*3|0];dot(x,y,a,c);if(a>.5){for(const[q,z]of[[1,0],[-1,0],[0,1],[0,-1]])dot(x+q,y+z,a*.35,c)}}
  for(let i=0;i<big;i++){const x=r()*w|0,y=r()*h|0,c=cols[r()*3|0];dot(x,y,1,c);for(let k=1;k<5;k++)for(const[q,z]of[[k,0],[-k,0],[0,k],[0,-k]])dot(x+q,y+z,.75/(k*k*.7+.3),c)}
  for(let i=0;i<px.length;i++)px[i]=Math.max(0,Math.min(255,L[i]+(r()-.5)*1.6));
  writeFileSync(`${out}/${name}.png`,png(w,h,px));}
sky('sky-lit',{seed:7,ramp:[[12,8,38],[64,42,190],[36,74,196]],lo:.40,hi:.68,stars:420,big:9});
sky('sky-dim',{seed:23,ramp:[[8,6,22],[38,27,108],[24,42,112]],lo:.42,hi:.72,stars:340,big:5});
sky('sky-window',{seed:41,ramp:[[5,4,13],[23,15,62],[11,27,66]],lo:.46,hi:.80,stars:300,big:6,w:1400,h:700});
sky('sky-ink',{seed:59,ramp:[[6,10,22],[15,30,66],[24,34,74]],lo:.46,hi:.80,stars:220,big:4});
