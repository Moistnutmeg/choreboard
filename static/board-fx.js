/* Pixel effects for the child's pages: bursts and confetti, always drawn inside one box, never over the rest of the page.
   Each box gets one small canvas, and nothing runs once the last piece is gone. Written for iOS 12 Safari: var and function only. */
var BoardFx = (function(){
  var K = 3; // one art pixel is 3 screen pixels
  var PARTY = ['#ff8fb1','#ffd36b','#8fcdf0','#82cfa5','#cdb8f2','#ffb38a'];
  // o outline, c the piece's colour, w shine
  var ART = {
    heart:  [".ooo.ooo.","owccoccco","occccccco","occccccco",".occccco.","..occco..","...oco...","....o...."],
    star:   ["....o....","...oco...","...oco...","ooocccooo","owcccccco",".occccco.",".occocco.","occo.occo","ooo...ooo"],
    bubble: ["..ooo..",".owcco.","owcccco","occccco","occccco",".occco.","..ooo.."],
    bit:    ["ccc","ccc"],
    strip:  ["cc","cc","cc","cc"],
    plus:   [".c.","ccc",".c."]
  };
  var sprites = {}, boxes = [];

  function calm(){ return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
  function pick(a){ return a[Math.floor(Math.random() * a.length)]; }
  function sprite(kind, colour){
    var key = kind + colour;
    if (sprites[key]) return sprites[key];
    var rows = ART[kind], c = document.createElement('canvas'), x = c.getContext('2d'), r, i, ch;
    c.width = rows[0].length; c.height = rows.length;
    for (r = 0; r < rows.length; r++) for (i = 0; i < rows[r].length; i++){
      ch = rows[r].charAt(i);
      if (ch === '.') continue;
      x.fillStyle = ch === 'o' ? '#2b4c7e' : ch === 'w' ? '#ffffff' : colour;
      x.fillRect(i, r, 1, 1);
    }
    return (sprites[key] = c);
  }
  function boxFor(host){
    var i, b;
    for (i = 0; i < boxes.length; i++) if (boxes[i].host === host) return boxes[i];
    b = {host: host, cv: document.createElement('canvas'), list: [], until: 0, rain: null, live: false};
    b.cv.className = 'fx'; b.cv.setAttribute('aria-hidden', 'true');
    boxes.push(b);
    return b;
  }
  function start(b){
    if (b.live) return;
    b.live = true;
    b.w = b.cv.width = Math.ceil(b.host.clientWidth / K); b.h = b.cv.height = Math.ceil(b.host.clientHeight / K);
    b.cv.style.width = b.w * K + 'px'; b.cv.style.height = b.h * K + 'px';
    b.host.appendChild(b.cv);
    var cx = b.cv.getContext('2d'), last = Date.now(), tick = 0;
    function stop(){
      b.live = false; b.list = []; b.until = 0; boxes.splice(boxes.indexOf(b), 1);
      if (b.cv.parentNode) b.cv.parentNode.removeChild(b.cv);
    }
    function step(){
      var now = Date.now(), dt = (now - last) / 1000, i, p, s;
      if (!document.documentElement.contains(b.host) || !b.host.offsetWidth) return stop();
      if (dt < 0.03) return requestAnimationFrame(step); // about 30 frames a second is plenty for pixels, and easy on an old iPad
      last = now; dt = Math.min(dt, 0.1); tick++;
      if (now < b.until && b.list.length < 80 && Math.random() < b.w / 280) add(b, Math.random() * b.w, -8, b.rain);
      cx.clearRect(0, 0, b.w, b.h);
      for (i = b.list.length - 1; i >= 0; i--){
        p = b.list[i];
        p.age += dt; p.vy += p.g * dt; p.x += (p.vx + Math.sin(p.age * 5 + p.seed) * p.sway) * dt; p.y += p.vy * dt;
        if (p.age > p.life || p.y > b.h + 10){ b.list.splice(i, 1); continue; }
        if (p.life - p.age < 0.35 && tick % 2) continue; // blink out
        s = p.s;
        cx.drawImage(s, Math.round(p.x - s.width / 2), Math.round(p.y - s.height / 2));
      }
      if (b.list.length || now < b.until) requestAnimationFrame(step); else stop();
    }
    requestAnimationFrame(step);
  }
  function add(b, x, y, o, angle, speed){
    var falls = angle === undefined;
    b.list.push({s: sprite(pick(o.kinds), pick(o.colours || PARTY)), x: x, y: y, age: 0, seed: Math.random() * 6,
      vx: falls ? 0 : Math.cos(angle) * speed, vy: falls ? 28 + Math.random() * 26 : Math.sin(angle) * speed - (o.lift || 0),
      g: falls ? 0 : (o.gravity === undefined ? 90 : o.gravity), sway: falls ? 14 : (o.sway || 0), life: falls ? 12 : (o.life || 0.9) * (0.75 + Math.random() * 0.5)});
  }
  /* One burst. x and y are screen pixels from the box's top left. */
  function burst(host, x, y, o){
    if (!host || !host.offsetWidth || calm()) return;
    var b = boxFor(host), n = o.n || 10, i;
    start(b);
    for (i = 0; i < n && b.list.length < 110; i++) add(b, x / K, y / K, o, (i + Math.random() * 0.7) / n * Math.PI * 2, (o.speed || 45) * (0.5 + Math.random() * 0.6));
  }
  /* Confetti falling from the top of the box for ms milliseconds. */
  function rain(host, ms, o){
    if (!host || !host.offsetWidth || calm()) return;
    var b = boxFor(host);
    b.rain = o || {kinds: ['bit','strip','bit','strip','star','heart']}; b.until = Date.now() + ms;
    start(b);
  }
  /* The middle of el, as [x, y] inside host. */
  function middle(host, el){
    var h = host.getBoundingClientRect(), r = el.getBoundingClientRect();
    return [r.left - h.left - host.clientLeft + r.width / 2, r.top - h.top - host.clientTop + r.height / 2];
  }
  return {burst: burst, rain: rain, middle: middle, busy: function(){ return boxes.length; }};
})();
