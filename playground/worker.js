// Runs Python off the page's own thread, so a loop that never ends cannot freeze the tab.
const PYODIDE = 'https://cdn.jsdelivr.net/npm/pyodide@314.0.8/';   // pinned: Python 3.14
const HELPERS = ['shims', 'runner', 'kafka_checks', 'hdfs_checks'];
let runner;

async function text(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url.pathname} answered ${r.status}`);
  return r.text();
}

async function start({ exercise, files }) {
  const here = new URL('./', import.meta.url), repo = new URL('../', here);
  const [{ loadPyodide }, ...sources] = await Promise.all([
    import(PYODIDE + 'pyodide.mjs'),
    ...files.map(f => text(new URL(f, repo))),
    ...HELPERS.map(h => text(new URL(`py/${h}.py`, here))),
  ]);
  const py = await loadPyodide({ indexURL: PYODIDE });
  const paths = [...files.map(f => `/lab/${f}`), ...HELPERS.map(h => `/helpers/${h}.py`)];
  paths.forEach((p, i) => {
    py.FS.mkdirTree(p.slice(0, p.lastIndexOf('/')));
    py.FS.writeFile(p, sources[i]);
  });
  py.runPython('import sys; sys.path.insert(0, "/helpers")');
  runner = py.pyimport('runner');
  runner.setup('/lab');
  runner.first_look(exercise, 'warm-up');       // import the lab files now, so the first run is quick
}

onmessage = async ({ data }) => {
  try {
    if (data.do === 'start') { await start(data); postMessage({ id: data.id }); }
    if (data.do === 'look') postMessage({ id: data.id, result: JSON.parse(runner.first_look(data.exercise, data.step)) });
    if (data.do === 'run') {
      const hints = JSON.stringify(data.errors);
      postMessage({ id: data.id, result: JSON.parse(runner.run(data.exercise, data.step, data.code, hints)) });
    }
  } catch (e) { postMessage({ id: data.id, failed: String(e.message || e) }); }
};
