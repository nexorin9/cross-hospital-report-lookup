"""任务 8：结论段归位确定性基线 + 三套版式召回。"""
from report_lookup.parse.blocks import separate_content_with_page_map
from report_lookup.extract.conclusion import extract_conclusions

LAYOUTS = {
    "社区中心": "<<PAGE 1>>\n<机构名已脱敏>社区卫生服务中心\n诊断意见: 血常规未见明显异常\n",
    "县级医院": "<<PAGE 1>>\n<机构名已脱敏>县第二人民医院\n印象: 双肺纹理增多\n",
    "Excel导出": "<<PAGE 1>>\nLIS_EXPORT\n诊断意见: 各项指标正常\n",
}

def test_conclusion_recall_across_layouts():
    hits = 0
    for text in LAYOUTS.values():
        blocks, _ = separate_content_with_page_map(text)
        result = extract_conclusions(blocks)
        if result:
            hits += 1
    assert hits == 3, "三套版式均应归位结论"
    assert hits / len(LAYOUTS) >= 0.85
