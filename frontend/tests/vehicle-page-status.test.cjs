const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');

class ApiRequestError extends Error {
  constructor(status) { super('API error'); this.status = status; }
}
const missing = new Error('NEXT_NOT_FOUND');
function pageWith(loadVehicle) {
  const source = fs.readFileSync(path.join(__dirname, '../src/app/(public)/vehicles/[id]/page.tsx'), 'utf8');
  const code = ts.transpileModule(source, { compilerOptions: {
    module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX,
  } }).outputText;
  const exports = {};
  new Function('exports', 'require', code)(exports, name => {
    if (name === 'react/jsx-runtime') return require(name);
    if (name === 'next/navigation') return { notFound() { throw missing; } };
    if (name.endsWith('/proposed-api')) return { ApiRequestError, catalogApi: { vehicle: loadVehicle } };
    if (name.endsWith('/VehicleDetailView')) return { VehicleDetailView: () => null };
    throw new Error(name);
  });
  return () => exports.default({ params: Promise.resolve({ id: 'vehicle-from-route' }) });
}

test('missing catalog vehicle invokes Next 404', async () => {
  await assert.rejects(pageWith(async () => { throw new ApiRequestError(404); })(), e => e === missing);
});
test('temporary API failures remain retryable instead of becoming 404', async () => {
  for (const error of [new ApiRequestError(503), new TypeError('Network unavailable')]) {
    const view = await pageWith(async () => { throw error; })();
    assert.equal(view.props.initialVehicle, undefined);
    assert.equal(view.props.vehicleId, 'vehicle-from-route');
  }
});
test('existing vehicle is passed to the detail view without another client load', async () => {
  const vehicle = { id: 'vehicle-from-route', name: 'Vehicle from catalog' };
  const view = await pageWith(async id => { assert.equal(id, vehicle.id); return vehicle; })();
  assert.equal(view.props.initialVehicle, vehicle);
});
