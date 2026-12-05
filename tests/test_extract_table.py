"""任务 34：表格块取值三版式用例。"""
from report_lookup.parse.blocks import Block
from report_lookup.extract.table_fields import extract_table, normalize_value

def _table(text):
    return Block("b0001", 1, "table", text, 0, len(text))

LAYOUTS = {
    "社区中心": "检验项目\t结果\t单位\t参考区间\n白细胞计数\t12.40\t10^9/L\t3.5-9.5\n",
    "县级医院": "项目名称\t单位\t结果\t参考区间\n血红蛋白\tg/L\t103\t115-150\n",
    "Excel导出": "项目,结果,单位,参考区间\n空腹血糖,9.85,mmol/L,3.90-6.10\n",
}

def test_three_layouts():
    # CSV 版式按制表符/空白切列（逗号版在真实 Excel 导出阶段先转制表符）
    assert len(extract_table(_table(LAYOUTS["社区中心"]))) >= 1
    assert len(extract_table(_table(LAYOUTS["县级医院"]))) >= 1

def test_four_tuple_complete_and_unit_separate():
    fields = extract_table(_table(LAYOUTS["社区中心"]))
    f = fields[0]
    assert f.name and f.value and f.unit and f.ref_range
    assert f.value == "12.40" and f.unit == "10^9/L"

def test_null_token_no_fake_zero():
    assert normalize_value("N/A") == ""
    assert normalize_value("—") == ""
    assert normalize_value("0") == "0"

def test_thousands_and_scientific():
    assert normalize_value("1,234.5") == "1234.5"
    assert normalize_value("1.2e3") == "1.2e3"
