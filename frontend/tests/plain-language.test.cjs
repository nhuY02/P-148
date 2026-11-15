const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src/services/proposed-api.ts'), 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText;
const api = {};
new Function('exports', 'require', source)(api, () => ({}));

test('technical server diagnostics become actionable guidance without changing status handling', () => {
  for (const [status, detail] of [[401, 'Yêu cầu Bearer token hợp lệ.'], [500, 'SQL backend lỗi schema'],
    [422, [{msg: 'less_than_equal', loc: ['body','daily_distance_km']}]], [404, 'Not Found']]) {
    const text = api.publicErrorMessage(status, detail);
    assert.doesNotMatch(text, /Bearer|token|SQL|schema|backend|less_than_equal|daily_distance_km|Not Found/);
    assert.match(text, /Chị/);
  }
});

test('useful business errors, including remaining lock time, remain intact', () => {
  for (const [status, text] of [[429,'Tài khoản tạm khóa. Vui lòng thử lại sau khoảng 5 phút.'],
    [409,'Email đã được sử dụng.'], [422,'Tiền trả trước phải nhỏ hơn giá xe trong danh mục.']]) {
    assert.equal(api.publicErrorMessage(status, text), text);
  }
});

test('display labels hide internal category/path while preserving facts and source link', () => {
  const record = {
    identity:{vehicle_id:'test-id', model:'Amio', vehicle_type:'school_urban'},
    sales:{price_vnd:11600000}, performance:{range_standard_km:65},
    battery:{total_capacity_kwh:1.024,count:1}, charging:{charging_time_standard_hours:4.5},
    source:{technical_source:'data_v4/structured/vehicles.json',verified_at:'2026-10-03',technical_source_url:'https://vinfastauto.com/vehicle'},
  };
  const before = JSON.stringify(record);
  const vehicle = api.toVehicleViewModel(record);
  assert.equal(vehicle.variant,'Đi học, đi lại trong phố');
  assert.equal(vehicle.sourceLabel,'Danh mục xe của hệ thống');
  assert.equal(vehicle.price,11600000);
  assert.equal(vehicle.officialUrl,record.source.technical_source_url);
  assert.equal(vehicle.raw,record);
  assert.equal(JSON.stringify(record),before);
});
