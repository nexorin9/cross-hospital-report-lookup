"""任务 8：模态路由分流 + 结论归位。"""
from report_lookup.parse.blocks import Block
from report_lookup.extract.router import route, forbid_advice, extract_from_block

def _block(bid, btype, text):
    return Block(bid, 1, btype, text, 0, len(text))

def test_route_three_buckets():
    blocks = [_block("b1","text","诊断意见: 正常"), _block("b2","table","项目\t结果"), _block("b3","image","<<IMAGE 超声>>")]
    r = route(blocks)
    assert len(r["text"]) == 1 and len(r["table"]) == 1 and len(r["image"]) == 1

def test_forbid_advice():
    assert forbid_advice("血常规正常") is True
    assert forbid_advice("建议随访") is False

def test_extract_from_block_uses_handler():
    b = _block("b1","table","项目\t结果\n白细胞\t12.4")
    fields, handler = extract_from_block(b, {"table": lambda blk: [{"name":"白细胞"}]})
    assert handler == "table" and len(fields) == 1

def test_missing_handler():
    b = _block("b1","image","<<IMAGE>>")
    fields, err = extract_from_block(b, {})
    assert fields == [] and err == "NO_HANDLER"
