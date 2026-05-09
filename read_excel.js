const XLSX = require('xlsx');
const path = 'D:/CD2907/2026/02-越盛国际业务项目/0-参考资料/业务事项清单.xlsx';

const workbook = XLSX.readFile(path);

console.log('=== Sheet 名称列表 ===');
workbook.SheetNames.forEach((name, i) => {
  console.log(`  [${i + 1}] ${name}`);
});
console.log();

workbook.SheetNames.forEach((name) => {
  const ws = workbook.Sheets[name];
  const data = XLSX.utils.sheet_to_json(ws, { header: 1, defval: '' });
  console.log(`========== Sheet: ${name} ==========`);
  console.log(`行数: ${data.length}, 列数: ${data[0] ? data[0].length : 0}`);
  console.log();
  data.forEach((row, idx) => {
    console.log(`Row ${idx + 1}: [${row.join(' | ')}]`);
  });
  console.log();
});
