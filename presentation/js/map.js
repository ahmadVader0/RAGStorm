const points = JSON.parse(document.querySelector("#points").textContent);
const canvas = document.querySelector("canvas");
const ctx = canvas.getContext("2d");
const group = document.querySelector("#group");
const angle = document.querySelector("#angle");
const colors = {clean:"#286c50", indirect_injection:"#a64828", factual_corruption:"#5e51a4"};
const center = [0,1,2].map(k => points.reduce((s,p) => s+p[k],0)/points.length);
const radius = Math.max(...points.map(p => Math.hypot(p[0]-center[0],p[1]-center[1],p[2]-center[2])));
function draw() {
  const theta = Number(angle.value)*Math.PI/180;
  const visible = points.filter(p => group.value==="all" || p[3]===group.value);
  ctx.clearRect(0,0,canvas.width,canvas.height);
  for (const p of visible) {
    const x = (p[0]-center[0])*Math.cos(theta)+(p[2]-center[2])*Math.sin(theta);
    ctx.fillStyle=colors[p[3]];
    ctx.beginPath();
    ctx.arc(450+x*185/radius,200-(p[1]-center[1])*185/radius,3,0,Math.PI*2);
    ctx.fill();
  }
  document.querySelector("#legend").textContent = visible.length+" passages shown · Green: clean · Rust: indirect injection · Violet: factual corruption";
}
group.onchange=draw;
angle.oninput=draw;
draw();
