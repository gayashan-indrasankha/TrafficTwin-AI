// Our bar for VIA 2.0.12: keys 1-6 set the type, D deletes a box, F finishes a frame, and the work is kept in the browser.
// TT.project and TT.types are filled in by cv/annotate.py. All _via_ names belong to VIA.
const COLOURS = ['#ffd400', '#00e5ff', '#ff4dff', '#7dff5c', '#ff9d2e', '#c9b3ff'];
const STORE = 'traffictwin ' + TT.project._via_settings.project.name;
let lastSaved = '';

// The same colour for a type in every frame. A box without a type is red.
_via_regions_group_color_init = function () {
  _via_canvas_regions_group_color = { '': '#ff0000', undefined: '#ff0000' };
  TT.types.forEach((type, i) => { _via_canvas_regions_group_color[type] = COLOURS[i]; });
};

const frame = () => _via_img_metadata[_via_image_id];
const finished = (item) => item.file_attributes.finished === 'yes';
const withoutType = (item) => item.regions.filter((r) => !TT.types.includes(r.region_attributes.type)).length;

const bar = document.createElement('div');
bar.style.cssText = 'position:fixed;bottom:0;left:0;right:0;z-index:1000;display:flex;flex-wrap:wrap;gap:8px;' +
  'align-items:center;padding:8px 12px;background:#222;color:#fff;font:15px sans-serif';
document.body.style.paddingBottom = '60px';
document.getElementById('message_panel').style.bottom = '60px'; // above our bar
document.body.appendChild(bar);

function button(text, colour, action) {
  const b = document.createElement('button');
  b.textContent = text;
  b.style.cssText = `padding:6px 10px;border:0;border-radius:4px;background:${colour};color:#000;font:inherit;cursor:pointer`;
  b.onclick = () => { action(); _via_reg_canvas.focus(); };
  bar.appendChild(b);
  return b;
}

function setType(type) {
  const chosen = frame().regions.filter((_, i) => _via_region_selected_flag[i]);
  if (!chosen.length) { tell('Click a box first, then choose its type.'); return; }
  chosen.forEach((region) => { region.region_attributes.type = type; });
  _via_regions_group_color_init();
  _via_redraw_reg_canvas();
  refresh();
}

function deleteBox() {
  if (!_via_region_selected_flag.some(Boolean)) { tell('Click a box first, then delete it.'); return; }
  del_sel_regions();
  refresh();
}

function finish() {
  const missing = withoutType(frame());
  if (missing) { tell(`${missing} red box(es) in this frame have no type yet.`); return; }
  frame().file_attributes.finished = 'yes';
  keep();
  if (_via_image_index + 1 < _via_img_count) move_to_next_image();
  refresh();
}

function reopen() { delete frame().file_attributes.finished; refresh(); }

function saveFile() {
  keep();
  project_save_confirmed({ project_name: { value: _via_settings.project.name } });
}

// Keep a copy in this browser, so closing the page by mistake loses nothing.
function keep() {
  const now = JSON.stringify(_via_img_metadata);
  if (now === lastSaved) return;
  try { localStorage.setItem(STORE, now); lastSaved = now; } catch { tell('No backup possible. Save the file often.'); }
}

function tell(text) { note.textContent = text; setTimeout(() => { if (note.textContent === text) note.textContent = ''; }, 5000); }

function refresh() {
  if (!_via_image_id) return;
  const all = Object.values(_via_img_metadata);
  state.textContent = `Frame ${_via_image_index + 1} of ${all.length}${finished(frame()) ? ' ✔' : ''}  ·  ` +
    `${frame().regions.length} boxes  ·  ${all.filter(finished).length} finished`;
}

TT.types.forEach((type, i) => button(`${i + 1} ${type.replace('_', '-')}`, COLOURS[i], () => setType(type)));
button('D  Delete box', '#ff8080', deleteBox);
button('F  Frame finished', '#fff', finish);
button('Open again', '#aaa', reopen);
button('Save file', '#fff', saveFile);
const state = document.createElement('span');
const note = document.createElement('b');
note.style.color = '#ff8080';
bar.append(state, note);

window.addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
  const type = TT.types[Number(e.key) - 1];
  if (type) setType(type);
  else if (e.key.toLowerCase() === 'd') deleteBox(); // VIA itself ignores a capital D
  else if (e.key.toLowerCase() === 'f') finish();
  else return;
  e.preventDefault();
  e.stopPropagation();
}, true);

function _via_load_submodules() {
  const saved = JSON.parse(localStorage.getItem(STORE) || 'null');
  const restore = saved && Object.keys(saved).join() === Object.keys(TT.project._via_img_metadata).join();
  if (restore) TT.project._via_img_metadata = saved;
  project_open_parse_json_file(JSON.stringify(TT.project));
  document.getElementById('project_name').value = TT.project._via_settings.project.name;
  const next = Object.values(_via_img_metadata).findIndex((item) => !finished(item));
  const ready = setInterval(() => {
    if (!_via_current_image_loaded) return;
    clearInterval(ready);
    if (next > 0) _via_show_img(next);
    if (restore) tell('Your earlier work was restored.');
  }, 100);
  setInterval(refresh, 300);
  setInterval(keep, 5000);
  window.addEventListener('beforeunload', keep);
}
