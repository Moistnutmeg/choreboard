/* Pixel art for the Choreboard pet. 16x16 grids, one string per row.
   o outline, b body, s shade, w shine. Written for iOS 12 Safari: var and function only.
   Sprite stages: egg, baby, kid, teen, adult. Face and accessories are drawn on top from anchors. */
var PetArt = (function(){
  var STAGE_NAMES = ['egg','baby','kid','teen','adult'];

  // One palette per egg colour: body, shade, bow/accent.
  var PALETTES = {
    sky:   {c:'#ff8fb1', b:'#9fd6f5', s:'#7fbfe6', p:'#ff8fb1', d:'#e0608a'},
    pink:  {c:'#ee6f9f', b:'#ffb8d0', s:'#f391b4', p:'#8fcdf0', d:'#5fb0e0'},
    mint:  {c:'#ff8fb1', b:'#a8e6c4', s:'#82cfa5', p:'#ff8fb1', d:'#e0608a'},
    lemon: {c:'#ff9a8a', b:'#fbe58a', s:'#e8cc62', p:'#ff8fb1', d:'#e0608a'},
    lilac: {c:'#ff8fb1', b:'#cdb8f2', s:'#b098df', p:'#ffd36b', d:'#e8a53a'},
    peach: {c:'#f0807f', b:'#ffcaa6', s:'#f0a67a', p:'#d9638c', d:'#b84a72'}
  };
  var BASE = {o:'#2b4c7e', w:'#ffffff', y:'#ffd36b', z:'#e8a53a', r:'#ff8fb1', k:'#e0608a', R:'#e04545', B:'#a8683a'};
  // Sleep screen: everything dimmed, it is night.
  var NIGHT = {o:'#16202f', b:'#4a6f8c', s:'#3b5a75', w:'#4a6f8c', p:'#8a4a62', c:'#8a4a62', d:'#6e3a4e', y:'#7a6a3a', z:'#5e5030', r:'#8a4a62', k:'#6e3a4e', R:'#8a3030', B:'#6e4a2c'};
  var SIL = '#7f9bbd';

  var EGG = [
    "................",
    "......oooo......",
    ".....obbbbo.....",
    "....obwwbbbo....",
    "...obwbbbbbbo...",
    "..obbbbbbbbbbo..",
    "..obbssbbbbbbo..",
    "..obbssbbbbbbo..",
    "..obbbbbbbssbo..",
    "..obbbbbbbssbo..",
    "..obbbbbbbbbbo..",
    "...obbbbbbbbo...",
    "...obbbbbbbbo...",
    "....obbbbbbo....",
    ".....oooooo.....",
    "................"];
  var CRACK1 = [[5,8],[6,7],[7,8],[8,7]];
  var CRACK2 = [[5,8],[6,7],[7,8],[8,7],[9,8],[10,7],[8,9],[7,10],[6,10],[9,5],[10,4]];

  var BABY = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "....oo....oo....",
    "...obboooobbo...",
    "..obbbbbbbbbbo..",
    "..obwwbbbbbbbo..",
    "..obwbbbbbbbbo..",
    "..obbbbbbbbbbo..",
    "..obbbbbbbbbbo..",
    "..obbbbbbbbbbo..",
    "...obssssssbo...",
    "....oooooooo....",
    "................"];
  var KID = [
    "................",
    "................",
    "................",
    "...oo......oo...",
    "..obbo....obbo..",
    "..obboooooobbo..",
    "..obbbbbbbbbbo..",
    "..obwwbbbbbbbo..",
    "..obwbbbbbbbbo..",
    "..obbbbbbbbbbo..",
    "..obbbbbbbbbbo..",
    "..obbbbbbbbbbo..",
    "..obssssssssbo..",
    "...oobbbbbboo...",
    "...obbo..obbo...",
    "...oooo..oooo..."];
  var TEEN = [
    "................",
    "..oo........oo..",
    "..obo......obo..",
    "..obbo....obbo..",
    "..obboooooobbo..",
    ".obbbbbbbbbbbbo.",
    ".obwwbbbbbbbbbo.",
    ".obwbbbbbbbbbbo.",
    ".obbbbbbbbbbbbo.",
    ".obbbbbbbbbbbbo.",
    ".obbbbbbbbbbbbo.",
    ".obbbbbbbbbbbbo.",
    ".obssssssssssbo.",
    "..oobbbbbbbboo..",
    "..obbo....obbo..",
    "..oooo....oooo.."];
  var ADULT = [
    "..oo........oo..",
    ".obbo......obbo.",
    ".obbbooooooobbo.",
    "obbbbbbbbbbbbbbo",
    "obwwbbbbbbbbbbbo",
    "obwbbbbbbbbbbbbo",
    "obbbbbbbbbbbbbbo",
    "obbbbbbbbbbbbbbo",
    "obbbbbbbbbbbbbbo",
    "obbbbbbbbbbbbbbo",
    ".obbbbbbbbbbbbo.",
    ".obssssssssssbo.",
    "..oobbbbbbbboo..",
    "..obbo....obbo..",
    "..oooo....oooo..",
    "................"];
  var ADULT_BOW = [[2,10,'p'],[2,11,'p'],[2,13,'p'],[2,14,'p'],[3,10,'p'],[3,11,'p'],[3,12,'d'],[3,13,'p'],[3,14,'p'],[4,10,'p'],[4,11,'p'],[4,13,'p'],[4,14,'p']];

  // Per-stage anchors. L and R are the top-left of each 2x2 eye, M the left end of the smile,
  // hat the top-left of the 6x3 hat, neck the scarf row and its first and last column.
  var STAGES = {
    egg:   {rows:EGG},
    baby:  {rows:BABY,  L:[8,5],  R:[8,9],  M:[11,6], cheeks:[[10,3],[10,4],[10,11],[10,12]], hat:[4,5], neck:[13,3,12]},
    kid:   {rows:KID,   L:[7,4],  R:[7,10], M:[10,6], cheeks:[[10,3],[10,4],[10,11],[10,12]], hat:[3,5], neck:[12,3,12]},
    teen:  {rows:TEEN,  L:[6,4],  R:[6,10], M:[9,6],  cheeks:[[9,2],[9,3],[9,12],[9,13]],     hat:[2,5], neck:[12,2,13]},
    adult: {rows:ADULT, L:[5,4],  R:[5,10], M:[8,6],  cheeks:[[8,2],[8,3],[8,12],[8,13]],     hat:[0,5], neck:[11,1,14], bow:ADULT_BOW}
  };

  var HAT = ["..oo..", ".oyyo.", "oyydyo"];
  var CROWN = ["y.yy.y", "yyyyyy", "zzzzzz"];
  var SANTA = ["..oRwo", ".oRRRo", "owwwwo"];
  var ANTLERS = ["B....B", "BB..BB", ".B..B."];

  function put(px, r, c, ch){ if (r >= 0 && r < 16 && c >= 0 && c < 16) px[r + ',' + c] = ch; }
  function layer(px, list, ch){ list.forEach(function(p){ put(px, p[0], p[1], p[2] || ch); }); }
  function stamp(px, rows, r0, c0){
    rows.forEach(function(row, i){ for (var j = 0; j < row.length; j++){ if (row[j] !== '.') put(px, r0 + i, c0 + j, row[j]); } });
  }
  function eye(at, kind){
    var r = at[0], c = at[1];
    if (kind === 'open')  return [[r,c],[r,c+1],[r+1,c],[r+1,c+1]];
    if (kind === 'shut')  return [[r+1,c],[r+1,c+1]];
    return [[r,c+1],[r+1,c],[r+1,c+2]]; // happy ^
  }
  function mouth(m, kind){
    var r = m[0], c = m[1];
    if (kind === 'sleep') return [[r+1,c+1],[r+1,c+2]];
    if (kind === 'open')  return [[r,c],[r,c+1],[r,c+2],[r,c+3],[r+1,c+1],[r+1,c+2]];
    return [[r,c],[r+1,c+1],[r+1,c+2],[r,c+3]];
  }
  function face(px, st, mood, blink){
    var eyes = mood === 'sleep' || (blink && mood === 'idle') ? 'shut' : (mood === 'idle' ? 'open' : 'happy');
    var mth = mood === 'sleep' ? 'sleep' : (mood === 'idle' ? 'smile' : 'open');
    layer(px, st.cheeks, 'c');
    layer(px, eye(st.L, eyes).concat(eye(st.R, eyes)), 'o');
    if (eyes === 'open') put(px, st.L[0], st.L[1], 'w');
    layer(px, mouth(st.M, mth), 'o');
  }
  function glasses(px, st){
    [st.L, st.R].forEach(function(e){
      var r = e[0], c = e[1], i;
      for (i = -1; i <= 2; i++){ put(px, r - 1, c + i, 'k'); put(px, r + 2, c + i, 'k'); }
      put(px, r, c - 1, 'k'); put(px, r + 1, c - 1, 'k'); put(px, r, c + 2, 'k'); put(px, r + 1, c + 2, 'k');
    });
    for (var c2 = st.L[1] + 3; c2 < st.R[1] - 1; c2++){ put(px, st.L[0], c2, 'k'); }
  }
  function antlers(px, st){
    stamp(px, ANTLERS, st.hat[0], st.hat[1]);
    var c = Math.floor((st.L[1] + 1 + st.R[1]) / 2);
    put(px, st.L[0] + 2, c, 'R'); put(px, st.L[0] + 2, c + 1, 'R'); // red nose
  }
  function scarf(px, st){
    var r = st.neck[0], c0 = st.neck[1], c1 = st.neck[2], c;
    for (c = c0; c <= c1; c++){ put(px, r, c, (c - c0) % 3 === 2 ? 'k' : 'r'); }
    put(px, r + 1, c1 - 2, 'r'); put(px, r + 2, c1 - 2, 'k');
  }

  // Pixel map {'row,col': char} for a stage. opts: blink, worn, crack (egg: 0, 1, 2).
  function pixels(stage, mood, opts){
    opts = opts || {};
    var st = STAGES[stage], px = {};
    stamp(px, st.rows, 0, 0);
    if (stage === 'egg'){
      if (opts.crack) layer(px, opts.crack > 1 ? CRACK2 : CRACK1, 'o');
      return px;
    }
    if (st.bow) layer(px, st.bow);
    face(px, st, mood, opts.blink);
    if (opts.worn === 'hat') stamp(px, HAT, st.hat[0], st.hat[1]);
    if (opts.worn === 'crown') stamp(px, CROWN, st.hat[0], st.hat[1]);
    if (opts.worn === 'santa') stamp(px, SANTA, st.hat[0], st.hat[1]);
    if (opts.worn === 'antlers') antlers(px, st);
    if (opts.worn === 'glasses') glasses(px, st);
    if (opts.worn === 'scarf') scarf(px, st);
    return px;
  }

  function colorFor(ch, pal, night){
    if (night) return NIGHT[ch];
    return pal[ch] || BASE[ch];
  }
  function svgFromPixels(px, color, night, sil){
    var pal = PALETTES[color] || PALETTES.sky, out = '<svg viewBox="0 0 16 16" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">';
    for (var k in px){
      var rc = k.split(','), fill = sil ? SIL : colorFor(px[k], pal, night);
      out += '<rect x="' + rc[1] + '" y="' + rc[0] + '" width="1" height="1" fill="' + fill + '"/>';
    }
    return out + '</svg>';
  }
  function svg(stage, mood, color, opts){
    opts = opts || {};
    return svgFromPixels(pixels(stage, mood, opts), color, false, opts.silhouette);
  }

  // Night version for the sleep screen: the top of the sleeping pet, as {x,y,fill} rects shifted to (x0, y0).
  function nightRects(stage, color, worn, x0, y0){
    var px = pixels(stage, 'sleep', {worn: worn, crack: 0}), pal = PALETTES[color] || PALETTES.sky, top = 99, k;
    for (k in px){ top = Math.min(top, +k.split(',')[0]); }
    var out = [];
    for (k in px){
      var rc = k.split(',');
      if (+rc[0] - top <= 9){ out.push([+rc[1] + x0, +rc[0] - top + y0, colorFor(px[k], pal, true)]); }
    }
    return out;
  }

  // ---- small sprites ----
  var POOP = ["...oo...","..obbo..",".oobboo.",".obbbbo.","oobbbboo","obobbobo","obbbbbbo","oooooooo"];
  function smallSvg(rows, map){
    var out = '<svg viewBox="0 0 ' + rows[0].length + ' ' + rows.length + '" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">';
    rows.forEach(function(row, r){
      for (var c = 0; c < row.length; c++){ if (row[c] !== '.') out += '<rect x="' + c + '" y="' + r + '" width="1" height="1" fill="' + map[row[c]] + '"/>'; }
    });
    return out + '</svg>';
  }
  function poopSvg(){ return smallSvg(POOP, {o:'#2b4c7e', b:'#b07a45'}); }
  var BALL = ["..oooo..",".orrwro.","orrwrrro","orwwrrro","orrrrrro","orrrrwro",".orrrro.","..oooo.."];
  function ballSvg(){ return smallSvg(BALL, {o:'#2b4c7e', r:'#ff8fb1', w:'#ffffff'}); }
  var KIBBLE = ["..oo..","oyyyyo","oyzyyo",".oooo."];
  function snackSvg(){ return smallSvg(KIBBLE, {o:'#2b4c7e', y:'#ffd36b', z:'#e8a53a'}); }

  // ---- room: 64x48 grid. rects are [x, y, w, h, colour]. Decor appears as presents are unlocked. ----
  function roomSvg(unlocked, night){
    var has = function(id){ return unlocked && unlocked.indexOf(id) !== -1; };
    var R = [];
    R.push([0,0,64,34,'#cfeaf7']);                       // wall
    var x; for (x = 0; x < 64; x += 8){ R.push([x,0,4,34,'#c6e4f3']); } // wallpaper stripes
    R.push([0,34,64,14,'#f1d9b8']);                      // floor
    for (x = 0; x < 64; x += 16){ R.push([x,38,1,10,'#e2c49c']); R.push([x+8,43,1,5,'#e2c49c']); }
    R.push([0,33,64,2,'#2b4c7e']);                       // skirting
    // window
    R.push([24,6,16,14,'#2b4c7e'], [26,8,12,10,night ? '#7fa9d6' : '#bfe2f5']);
    if (night) R.push([34,9,3,3,'#ffe9a8'], [34,9,1,1,'#7fa9d6'], [27,9,1,1,'#ffffff'], [29,15,1,1,'#ffffff'], [36,16,1,1,'#ffffff']); // moon and stars
    else R.push([34,9,3,3,'#ffd36b'], [27,15,3,2,'#ffffff']); // sun and a cloud
    R.push([31,8,2,10,'#2b4c7e'], [26,12,12,2,'#2b4c7e']);
    R.push([23,20,18,2,'#2b4c7e']);                      // sill
    // food bowl (always there)
    R.push([6,40,10,4,'#2b4c7e'], [7,40,8,3,'#8fcdf0'], [7,40,8,1,'#bfe2f5'], [8,44,6,1,'#2b4c7e']);
    if (has('rug')){ R.push([18,43,32,5,'#2b4c7e'], [19,44,30,3,'#ff8fb1'], [22,45,24,1,'#ffffff'], [19,46,2,1,'#ffffff'], [32,46,2,1,'#ffffff'], [44,46,2,1,'#ffffff']); }
    if (has('plant')){ R.push([3,28,10,2,'#7cc98f'], [6,24,4,6,'#5fb27a'], [1,26,4,3,'#7cc98f'], [11,26,4,3,'#7cc98f'], [3,30,10,6,'#2b4c7e'], [4,30,8,5,'#d9a06a']); }
    if (has('lamp')){
      R.push([55,10,4,1,'#2b4c7e'], [54,11,6,5,'#2b4c7e'], [55,12,4,3,'#ffd36b'], [56,16,2,13,'#2b4c7e'], [53,29,8,2,'#2b4c7e'], [54,30,6,1,'#8fcdf0']); }
    if (has('poster')){ R.push([6,6,12,15,'#2b4c7e'], [8,8,8,11,'#ffffff'], [11,10,2,2,'#ffd36b'], [10,12,4,1,'#ffd36b'], [11,13,2,2,'#ffd36b'], [9,16,6,1,'#ff8fb1'], [9,17,4,1,'#8fcdf0']); }
    var out = '<svg viewBox="0 0 64 48" preserveAspectRatio="xMidYMid slice" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">';
    R.forEach(function(r){ if (r[2] > 0 && r[3] > 0) out += '<rect x="' + r[0] + '" y="' + r[1] + '" width="' + r[2] + '" height="' + r[3] + '" fill="' + r[4] + '"/>'; });
    return out + '</svg>';
  }

  // ---- the sky behind the pet on the chart: 55x61 grid. The rainbow gains one stripe at a time, outside first. ----
  var STRIPES = ['#ff9fb6','#ffc08f','#ffe08a','#a8e6c4','#8fcdf0','#cdb8f2'];
  function sceneSvg(stripes, night){
    var out = '<svg viewBox="0 0 55 61" preserveAspectRatio="xMidYMax slice" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">', x, y, i, run;
    function rect(a, b, w, h, f){ out += '<rect x="' + a + '" y="' + b + '" width="' + w + '" height="' + h + '" fill="' + f + '"/>'; }
    rect(0, 0, 55, 61, night ? '#a5c8ea' : '#dff3fc');
    if (night){
      [[49,20],[41,5],[31,3],[22,6],[4,18],[52,33],[3,34]].forEach(function(p){ rect(p[0], p[1], 1, 1, '#ffffff'); });
      rect(5, 3, 5, 7, '#ffe9a8'); rect(4, 4, 7, 5, '#ffe9a8'); rect(8, 3, 3, 4, '#a5c8ea');
    } else {
      rect(5, 3, 5, 7, '#ffd36b'); rect(4, 4, 7, 5, '#ffd36b');
    }
    function stripeAt(px, py){ var dx = px + 0.5 - 27.5, dy = py + 0.5 - 38, d = Math.sqrt(dx * dx + dy * dy); return d >= 27 || d < 15 ? -1 : Math.floor((27 - d) / 2); }
    for (y = 11; y < 53 && stripes > 0; y++){
      for (x = 0; x < 55; x = run){
        i = y < 38 ? stripeAt(x, y) : stripeAt(x, 37);
        for (run = x + 1; run < 55 && (y < 38 ? stripeAt(run, y) : stripeAt(run, 37)) === i; run++){}
        if (i >= 0 && i < stripes) rect(x, y, run - x, 1, STRIPES[i]);
      }
    }
    rect(0, 53, 55, 8, night ? '#8cc4a6' : '#b5e6c8'); rect(0, 53, 55, 1, night ? '#6fae8b' : '#82cfa5');
    [[4,56],[12,58],[21,55],[33,58],[43,56],[50,59]].forEach(function(p){ rect(p[0], p[1], 2, 1, night ? '#6fae8b' : '#82cfa5'); });
    return out + '</svg>';
  }
  var CLOUD = ["....www.....","..wwwwwww...",".wwwwwwwwww.","wwwwwwwwwwww"];
  function cloudSvg(){ return smallSvg(CLOUD, {w:'#ffffff'}); }

  return {
    STAGE_NAMES: STAGE_NAMES, COLORS: ['sky','pink','mint','lemon','lilac','peach'], PALETTES: PALETTES, svg: svg, pixels: pixels, nightRects: nightRects,
    poopSvg: poopSvg, ballSvg: ballSvg, snackSvg: snackSvg, roomSvg: roomSvg, sceneSvg: sceneSvg, cloudSvg: cloudSvg
  };
})();
