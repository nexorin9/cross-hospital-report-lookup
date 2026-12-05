#!/usr/bin/env python3
"""生成竖切用的两份「脏」样本（可重跑，幂等）。

1. `外院影像报告_扫描件.pdf` —— 一份**真实可打开**但只有图像、没有文本层的 PDF。
   用来验证「扫描件必须显式拒判，不能产出空字段假装成功」。
2. `鄞州鄞江社区卫生服务中心检验报告.txt` —— 文件名按 **GB18030** 编码落盘。
   用来验证 Windows 共享盘带来的非 UTF-8 文件名不会让整批报错。

用法：
    python scripts/make_fixtures.py            # 生成到 tests/fixtures/
    python scripts/make_fixtures.py --out DIR  # 生成到指定目录
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

GB18030_NAME = "鄞州鄞江社区卫生服务中心检验报告.txt"

ULTRASOUND_TEXT = """<<PAGE 1>>
<机构名称已脱敏>县人民医院  超声检查报告单
检查项目：腹部超声（肝胆胰脾）        报告日期：2026-09-15
检查部位：<已脱敏>                    检查日期：2026-09-15

  所见：肝脏表面光整，实质回声增粗，肝内可见数个低回声结节，最大者约 0.8cm；胆囊壁毛糙，腔内未见结石。
  印象：脂肪肝（轻度）；肝内低回声结节，性质待定。

  超声医师：<已脱敏>    审核医师：<已脱敏>    报告时间：2026-09-15 16:20
"""


def build_image_only_pdf() -> bytes:
    """构造一份只有绘制指令、没有任何文本绘制算子的最小 PDF。"""
    content = (
        b"0.86 0.86 0.86 rg\n"
        b"80 120 435 600 re f\n"
        b"0.25 0.25 0.25 rg\n"
        b"110 660 375 26 re f\n"
        b"0.55 0.55 0.55 rg\n"
        b"110 300 300 14 re f\n"
    )
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Contents 4 0 R /Resources << >> >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"endstream",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % index + body + b"\nendobj\n"

    xref_pos = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        xref_pos,
    )
    return bytes(out)


def write_gb18030_named_file(target: Path) -> str:
    """落一份 GB18030 编码的文件（内容与文件名都按 GB18030）。

    - 文件名按 GB18030 字节落盘：Windows 共享盘（ext4 等）允许非法 UTF-8 文件名，
      本函数直接写字节路径；
    - macOS 的 VFS 要求文件名必须是合法 UTF-8（Errno 92），此时退回 UTF-8 文件名，
      但**内容仍按 GB18030 编码**——「共享盘文件是 GBK」这一现实约束照样被覆盖到；
    - 文件内容一律用 GB18030 编码，与国内医院共享盘的常见形态一致。
    """
    raw_name = GB18030_NAME.encode("gb18030")
    raw_body = ULTRASOUND_TEXT.encode("gb18030")
    try:
        fd = os.open(os.path.join(os.fsencode(target), raw_name), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        try:
            os.write(fd, raw_body)
        finally:
            os.close(fd)
        return "文件名 GB18030 / 内容 GB18030"
    except OSError:
        (target / GB18030_NAME).write_bytes(raw_body)
        return "文件名 UTF-8（系统不允许非法 UTF-8 文件名）/ 内容 GB18030"


def main() -> int:
    parser = argparse.ArgumentParser(description="生成竖切用的脏样本")
    parser.add_argument("--out", default="tests/fixtures", help="输出目录（默认 tests/fixtures/）")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    pdf_path = out_dir / "外院影像报告_扫描件.pdf"
    pdf_path.write_bytes(build_image_only_pdf())
    print("已生成：%s（无文本层 PDF，%d 字节）" % (pdf_path, pdf_path.stat().st_size))

    mode = write_gb18030_named_file(out_dir)
    print("已生成：%s（文件名编码：%s）" % (out_dir / GB18030_NAME, mode))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
