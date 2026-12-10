// Persistent JSON-lines LaTeX → SVG worker. Install with npm ci in courses/.
const {mathjax} = require('mathjax-full/js/mathjax.js');
const {TeX} = require('mathjax-full/js/input/tex.js');
const {SVG} = require('mathjax-full/js/output/svg.js');
const {liteAdaptor} = require('mathjax-full/js/adaptors/liteAdaptor.js');
const {RegisterHTMLHandler} = require('mathjax-full/js/handlers/html.js');
const {AllPackages} = require('mathjax-full/js/input/tex/AllPackages.js');
const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const doc = mathjax.document('', {
  InputJax: new TeX({packages: AllPackages}),
  OutputJax: new SVG({fontCache: 'none'}),
});
require('readline').createInterface({input: process.stdin}).on('line', line => {
  try {
    const request = JSON.parse(line);
    const node = doc.convert(request.tex, {display: request.display !== false});
    const svg = adaptor.outerHTML(adaptor.firstChild(node));
    if (svg.includes('data-mjx-error') || svg.includes('data-mml-node="merror"')) {
      throw new Error('Invalid LaTeX: ' + request.tex);
    }
    process.stdout.write(JSON.stringify({svg}) + '\n');
  } catch (error) {
    process.stdout.write(JSON.stringify({error: error.message}) + '\n');
  }
});
