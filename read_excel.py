# -*- coding: utf-8 -*-
import openpyxl
import sys

filepath = r'D:\CD2907\2026\02-越盛国际业务项目\0-参考资料\业务事项清单.xlsx'
wb = openpyxl.load_workbook(filepath)

print('=== Sheet 名称列表 ===')
for name in wb.sheetnames:
    print(f'  [Sheet] {name}')
print()

for name in wb.sheetnames:
    ws = wb[name]
    print(f'========== Sheet: {name} ==========')
    print(f'行数: {ws.max_row}, 列数: {ws.max_column}')
    print()
    for row_idx, row in enumerate(ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=False), start=1):
        vals = [cell.value for cell in row]
        print(f'Row {row_idx}: {vals}')
    print()
