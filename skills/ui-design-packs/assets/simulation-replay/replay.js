/* Original Apache-2.0 read-only playback of reported samples. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.SimulationReplay = api;
})(globalThis, function () {
  'use strict';
  const RAW = 'arthera.passive_tabletop_timestep_comparison.v1';
  const BUNDLE = 'aria.passive-timestep-replay.v1';
  const MAX_BYTES = 128 * 1024;
  const finite = (n, max) => typeof n === 'number' && Number.isFinite(n) && n >= 0 && n <= max;
  const approx = (a, b) => Math.abs(a - b) <= 1.5e-9;
  function requireData(ok, message) { if (!ok) throw new Error(message); }
  function run(value, end) {
    requireData(value && finite(value.timestep_s, 1) && value.timestep_s > 0 &&
      Number.isInteger(value.steps) && value.steps > 0 && value.steps <= 1e7 &&
      approx(value.steps * value.timestep_s, end) &&
      value.first_contact && Number.isInteger(value.first_contact.step) &&
      value.first_contact.step >= 0 && value.first_contact.step <= value.steps &&
      finite(value.first_contact.time_s, end) &&
      approx(value.first_contact.step * value.timestep_s, value.first_contact.time_s) &&
      finite(value.final_height_m, 1000), 'Invalid run timing, contact, or height.');
    return {dt: value.timestep_s, contact: value.first_contact.time_s, height: value.final_height_m};
  }
  function parse(input) {
    const embedded = input?.schema === BUNDLE;
    const r = embedded ? input.report : input;
    requireData(r?.schema === RAW && r.simulation_only === true &&
      r.interpretation === 'two_timestep_sensitivity_only' &&
      typeof r.engine === 'string' && /^[A-Za-z0-9.-]{1,32}$/.test(r.engine) &&
      typeof r.engine_version === 'string' && /^[A-Za-z0-9.-]{1,32}$/.test(r.engine_version) &&
      typeof r.scene_sha256 === 'string' && /^[a-f0-9]{64}$/.test(r.scene_sha256), 'Unsupported passive simulation report.');
    const end = r.final_sample_time_s, count = r.common_sample_count;
    requireData(finite(end, 86400) && end > 0 && Number.isInteger(count) && count >= 2 && count <= 1000 &&
      finite(r.max_sampled_height_difference_m, 1000) && finite(r.absolute_final_height_difference_m, 1000) &&
      finite(r.absolute_first_contact_difference_s, end), 'Invalid comparison summary.');
    const coarse = run(r.coarse, end), fine = run(r.fine, end);
    requireData(coarse.dt > fine.dt && approx(Math.abs(coarse.contact - fine.contact), r.absolute_first_contact_difference_s) &&
      approx(Math.abs(coarse.height - fine.height), r.absolute_final_height_difference_m) &&
      r.max_sampled_height_difference_m + 1.5e-9 >= r.absolute_final_height_difference_m, 'Inconsistent comparison summary.');
    const samples = [];
    if (embedded) {
      requireData(Array.isArray(input.samples) && input.samples.length === count, 'The trace does not match the reported sample count.');
      for (const a of input.samples) {
        requireData(a && finite(a.time_s, end) && finite(a.coarse_height_m, 1000) && finite(a.fine_height_m, 1000) &&
          (!samples.length || samples.at(-1).time < a.time_s), 'Invalid or unordered trace samples.');
        samples.push({time: a.time_s, coarse: a.coarse_height_m, fine: a.fine_height_m});
      }
      const final = samples.at(-1);
      requireData(approx(final.time, end) && approx(final.coarse, coarse.height) && approx(final.fine, fine.height) &&
        approx(Math.max(...samples.map(s => Math.abs(s.coarse - s.fine))), r.max_sampled_height_difference_m),
      'Trace endpoints or maximum difference do not agree with the report.');
    }
    return {coarse, fine, samples, count, engine: r.engine, version: r.engine_version, scene: r.scene_sha256,
      end, delta: r.max_sampled_height_difference_m};
  }
  function contactBracket(samples, time) {
    const following = samples.findIndex(x => x.time >= time);
    if (following < 0) return {before: samples.length - 1, after: -1, exact: false};
    if (approx(samples[following].time, time)) return {before: following, after: following, exact: true};
    return {before: following - 1, after: following, exact: false};
  }
  const sec = x => (x.toFixed(6).replace(/0+$/, '').replace(/\.$/, '')) + ' s';

  function mount(el) {
    el.innerHTML = `
      <p class="sim-error" data-error role="status"></p>
      <div data-result hidden>
        <div class="sim-stats">
          <div><span>First contact · coarse</span><strong data-coarse></strong></div>
          <div><span>First contact · fine</span><strong data-fine></strong></div>
          <div><span>Largest sampled height gap</span><strong data-delta></strong></div>
        </div>
        <p data-source class="sim-meta"></p>
        <div data-player hidden>
          <svg data-plot viewBox="0 0 600 210" aria-hidden="true">
            <path d="M43 30v145h521" class="sim-axis"/>
            <path data-line-a class="sim-line sim-a"/><path data-line-b class="sim-line sim-b"/>
            <circle r="5" data-dot-a class="sim-dot sim-a"/><circle r="4" data-dot-b class="sim-dot sim-b"/>
          </svg>
          <p class="sim-meta" data-current></p>
          <div class="sim-controls">
            <button type="button" data-play>Play recorded samples</button>
            <button type="button" data-contact>Inspect coarse first contact</button>
          </div>
          <label>Recorded sample <input type="range" min="0" value="0" data-scrub></label>
        </div>
        <p data-note role="status"></p>
        <details><summary>Show source fingerprint and limitations</summary><p class="sim-meta">Scene SHA-256: <code data-sha></code></p><p>This is a check between two time steps in a passive simulation, not convergence or real-world validation. Connecting lines only guide the eye between observed samples.</p></details>
      </div>`;
    const q = name => el.querySelector('[data-' + name + ']');
    let current = null, index = 0, timer = null, maxY = 1;
    function stop() {
      if (timer !== null) clearInterval(timer);
      timer = null;
      q('play').textContent = 'Play recorded samples';
    }
    const xx = s => 43 + 521 * s.time / current.end;
    const yy = h => 175 - 146 * h / maxY;
    function select(i) {
      index = i;
      const s = current.samples[i];
      q('scrub').value = String(i);
      q('scrub').setAttribute('aria-valuetext', sec(s.time));
      for (const [k, kind] of [['a','coarse'],['b','fine']]) {
        q('dot-' + k).setAttribute('cx', xx(s));
        q('dot-' + k).setAttribute('cy', yy(s[kind]));
      }
      q('current').textContent = sec(s.time) + ' sampled · coarse ' + (s.coarse * 1000).toFixed(3) +
        ' mm · fine ' + (s.fine * 1000).toFixed(3) + ' mm (center height)';
    }
    function load(raw) {
      stop(); current = null; q('result').hidden = true; q('player').hidden = true; q('error').textContent = '';
      try { current = parse(raw); }
      catch (e) { q('error').textContent = e.message; return false; }
      q('coarse').textContent = sec(current.coarse.contact);
      q('fine').textContent = sec(current.fine.contact);
      q('delta').textContent = (current.delta * 1000).toFixed(3) + ' mm';
      q('source').textContent = current.engine + ' ' + current.version + ' · ' + current.count +
        ' common samples · ' + (current.coarse.dt * 1000) + ' ms vs ' + (current.fine.dt * 1000) + ' ms · ' + sec(current.end) + ' run';
      q('sha').textContent = current.scene;
      const hasTrace = current.samples.length > 0;
      q('note').textContent = hasTrace ? 'Recorded-sample playback; use the scrubber without playing.' :
        'This report contains a summary only. No trace frames were supplied, so no playback is shown.';
      q('player').hidden = !hasTrace;
      if (hasTrace) {
        maxY = Math.max(.001, ...current.samples.map(s => Math.max(s.coarse, s.fine)));
        q('scrub').max = String(current.samples.length - 1);
        for (const [k, kind] of [['a','coarse'],['b','fine']]) {
          q('line-' + k).setAttribute('d', current.samples.map((s,i) =>
            (i ? 'L' : 'M') + xx(s).toFixed(2) + ' ' + yy(s[kind]).toFixed(2)).join(' '));
        }
        select(0);
      }
      q('result').hidden = false;
      return true;
    }
    q('scrub').addEventListener('input', () => {
      if (!current?.samples.length) return;
      stop(); select(Number(q('scrub').value)); q('note').textContent = 'Showing an observed sample.';
    });
    q('contact').addEventListener('click', () => {
      if (!current?.samples.length) return;
      stop();
      const b = contactBracket(current.samples, current.coarse.contact);
      if (b.before >= 0) select(b.before);
      const nearby = [b.before, b.after].filter((i,n,arr) => i >= 0 && arr.indexOf(i) === n)
        .map(i => sec(current.samples[i].time)).join(' and ');
      q('note').textContent = 'Coarse first contact: ' + sec(current.coarse.contact) + '. ' +
        (b.exact ? 'There is an observed sample at this time.' :
          'No frame was sampled at the event time. Available neighboring samples: ' + nearby + '.');
    });
    q('play').addEventListener('click', () => {
      if (!current?.samples.length) return;
      if (timer !== null) { stop(); return; }
      if (index >= current.samples.length - 1) select(0);
      q('note').textContent = 'Stepping through recorded samples; this is not real-time playback.';
      q('play').textContent = 'Pause';
      timer = setInterval(() => {
        if (++index >= current.samples.length) { stop(); index = current.samples.length - 1; return; }
        select(index);
        if (index === current.samples.length - 1) stop();
      }, 320);
    });
    return {load, stop};
  }
  return {MAX_BYTES, parse, contactBracket, mount};
});
