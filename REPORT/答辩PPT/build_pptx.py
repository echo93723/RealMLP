#!/usr/bin/env python3
"""Generate the course-defense PPTX without external PowerPoint libraries."""

from __future__ import annotations

import os
import zipfile
from xml.sax.saxutils import escape

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "答辩PPT.pptx")
ASSETS = os.path.join(BASE, "assets")

PX = 9525  # 1 CSS px at 96 dpi in EMU

PRIMARY = "6F7F5A"
DARK = "3C4733"
LIGHT = "D8D2A7"
PALE = "F4EED9"
TEXT = "3C4733"
MUTED = "6F7F5A"
FAINT = "6F7F5A"
LINE = "A9B482"
WHITE = "FFFFFF"
WARN = "6F7F5A"


def emu(px: float) -> int:
    return int(round(px * PX))


def sz(px: float) -> int:
    return int(round(px * 0.75 * 100))


def xml_escape(s: str) -> str:
    return escape(s)


NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}

RELS = {
    "office": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument",
    "core": "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties",
    "app": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties",
    "slide": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide",
    "master": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster",
    "layout": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout",
    "theme": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme",
    "image": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
}

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
  {slides}
</Types>
"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="{office}" Target="ppt/presentation.xml"/>
  <Relationship Id="rId2" Type="{core}" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="{app}" Target="docProps/app.xml"/>
</Relationships>
""".format(**RELS)

CORE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>RealMLP 复现课程答辩</dc:title>
  <dc:subject>数据分析与数据挖掘实践</dc:subject>
  <dc:creator>区颖欣</dc:creator>
  <cp:lastModifiedBy>区颖欣</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">2026-12-12T00:00:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2026-12-12T00:00:00Z</dcterms:modified>
</cp:coreProperties>
"""

APP = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Microsoft Office PowerPoint</Application>
  <PresentationFormat>On-screen Show (16:9)</PresentationFormat>
  <Slides>{n}</Slides>
  <Notes>0</Notes>
  <HiddenSlides>0</HiddenSlides>
  <SlideTitles>{titles}</SlideTitles>
</Properties>
"""

THEME = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="{a}" name="Academic Blue">
  <a:themeElements>
    <a:clrScheme name="Academic">
      <a:dk1><a:srgbClr val="3C4733"/></a:dk1>
      <a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="6F7F5A"/></a:dk2>
      <a:lt2><a:srgbClr val="F4EED9"/></a:lt2>
      <a:accent1><a:srgbClr val="6F7F5A"/></a:accent1>
      <a:accent2><a:srgbClr val="A9B482"/></a:accent2>
      <a:accent3><a:srgbClr val="3C4733"/></a:accent3>
      <a:accent4><a:srgbClr val="D8D2A7"/></a:accent4>
      <a:accent5><a:srgbClr val="F4EED9"/></a:accent5>
      <a:accent6><a:srgbClr val="6F7F5A"/></a:accent6>
      <a:hlink><a:srgbClr val="6F7F5A"/></a:hlink>
      <a:folHlink><a:srgbClr val="3C4733"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="Academic">
      <a:majorFont><a:latin typeface="Arial"/><a:ea typeface="Microsoft YaHei"/><a:cs typeface="Arial"/></a:majorFont>
      <a:minorFont><a:latin typeface="Arial"/><a:ea typeface="Microsoft YaHei"/><a:cs typeface="Arial"/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="Academic">
      <a:fillStyleLst>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
      </a:fillStyleLst>
      <a:lnStyleLst>
        <a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>
        <a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>
        <a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>
      </a:lnStyleLst>
      <a:effectStyleLst>
        <a:effectStyle><a:effectLst/></a:effectStyle>
        <a:effectStyle><a:effectLst/></a:effectStyle>
        <a:effectStyle><a:effectLst/></a:effectStyle>
      </a:effectStyleLst>
      <a:bgFillStyleLst>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
      </a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>
""".format(a=NS["a"])

SLIDE_MASTER = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="{a}" xmlns:r="{r}" xmlns:p="{p}">
  <p:cSld>
    <p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
  <p:txStyles>
    <p:titleStyle><a:lvl1pPr algn="l"><a:defRPr sz="3200" b="1"><a:solidFill><a:srgbClr val="3C4733"/></a:solidFill></a:defRPr></a:lvl1pPr></p:titleStyle>
    <p:bodyStyle><a:lvl1pPr algn="l"><a:defRPr sz="2000"><a:solidFill><a:srgbClr val="3C4733"/></a:solidFill></a:defRPr></a:lvl1pPr></p:bodyStyle>
    <p:otherStyle><a:lvl1pPr algn="l"><a:defRPr sz="1800"><a:solidFill><a:srgbClr val="3C4733"/></a:solidFill></a:defRPr></a:lvl1pPr></p:otherStyle>
  </p:txStyles>
</p:sldMaster>
""".format(**NS)

SLIDE_LAYOUT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="{a}" xmlns:r="{r}" xmlns:p="{p}" type="blank" preserve="1">
  <p:cSld name="Blank">
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>
""".format(**NS)


class Slide:
    def __init__(self, index: int):
        self.index = index
        self.shapes: list[str] = []
        self.images: list[str] = []
        self._next_id = 2

    def _new_id(self) -> int:
        i = self._next_id
        self._next_id += 1
        return i

    def rect(self, x, y, w, h, fill=WHITE, line=None, radius=False):
        sid = self._new_id()
        geom = "roundRect" if radius else "rect"
        line_xml = (
            f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
            if line
            else "<a:ln><a:noFill/></a:ln>"
        )
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Shape {sid}"/>'
            f"<p:cNvSpPr/><p:nvPr/></p:nvSpPr>"
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/>'
            f'<a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>{line_xml}</p:spPr>'
            f"<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>"
        )

    def text(
        self,
        x,
        y,
        w,
        h,
        content: str,
        px=20,
        color=TEXT,
        bold=False,
        align="left",
        valign="top",
        font="Microsoft YaHei",
        line_spacing=1.22,
        margin=6,
    ):
        sid = self._new_id()
        algn = {"left": "l", "center": "ctr", "right": "r"}[align]
        anchor = {"top": "t", "middle": "ctr", "bottom": "b"}[valign]
        b = "1" if bold else "0"
        lines = content.split("\n")
        paras = []
        for line in lines:
            t = xml_escape(line)
            paras.append(
                f'<a:p><a:pPr algn="{algn}"><a:lnSpc><a:spcPct val="{int(line_spacing * 100000)}"/></a:lnSpc></a:pPr>'
                f'<a:r><a:rPr lang="zh-CN" sz="{sz(px)}" b="{b}">'
                f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                f'<a:latin typeface="{font}"/><a:ea typeface="{font}"/>'
                f"</a:rPr><a:t>{t}</a:t></a:r></a:p>"
            )
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Text {sid}"/>'
            f'<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/>'
            f'<a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" anchor="{anchor}" '
            f'lIns="{emu(margin)}" tIns="{emu(margin)}" rIns="{emu(margin)}" bIns="{emu(margin)}"/>'
            f"<a:lstStyle/>{''.join(paras)}</p:txBody></p:sp>"
        )

    def image(self, filename: str, x, y, w, h):
        path = os.path.join(ASSETS, filename)
        if not os.path.isfile(path):
            raise FileNotFoundError(path)
        rid = f"rId{len(self.images) + 2}"
        self.images.append(
            f'<Relationship Id="{rid}" Type="{RELS["image"]}" Target="../media/{filename}"/>'
        )
        sid = self._new_id()
        self.shapes.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{sid}" name="{filename}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/>'
            f'<a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
        )

    def table(self, x, y, w, h, col_widths, rows, font_px=18, header_fill=PRIMARY):
        row_h = h / len(rows)
        cx = x
        for ci, cw in enumerate(col_widths):
            for ri, row in enumerate(rows):
                cell_text = row[ci]
                fill = header_fill if ri == 0 else (WHITE if ri % 2 else PALE)
                color = WHITE if ri == 0 else TEXT
                self.rect(cx, y + ri * row_h, cw, row_h, fill=fill, line=LINE)
                self.text(
                    cx,
                    y + ri * row_h,
                    cw,
                    row_h,
                    cell_text,
                    px=font_px,
                    color=color,
                    bold=(ri == 0),
                    align="left" if ci == 0 else "center",
                    valign="middle",
                    margin=8,
                )
            cx += cw

    def xml(self) -> str:
        rels = [
            f'<Relationship Id="rId1" Type="{RELS["layout"]}" Target="../slideLayouts/slideLayout1.xml"/>'
        ] + self.images
        rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(rels)
            + "</Relationships>"
        )
        slide_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<p:sld xmlns:a="{NS["a"]}" xmlns:r="{NS["r"]}" xmlns:p="{NS["p"]}">'
            "<p:cSld><p:spTree>"
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            + "".join(self.shapes)
            + "</p:spTree></p:cSld>"
            "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>"
        )
        return slide_xml, rels_xml


def header(slide: Slide, section: str, title: str, page: int):
    slide.rect(0, 0, 1280, 72, fill=PRIMARY)
    slide.text(60, 16, 520, 34, section, px=18, color=WHITE, bold=True, valign="middle")
    slide.text(
        60, 84, 1100, 46, title, px=34, color=PRIMARY, bold=True, valign="middle"
    )
    slide.rect(60, 136, 1160, 1, fill=LINE)
    slide.text(
        60,
        672,
        800,
        24,
        "数据分析与数据挖掘实践 · RealMLP 复现",
        px=14,
        color=FAINT,
        valign="middle",
    )
    slide.text(
        1130,
        672,
        90,
        24,
        f"{page:02d} / 10",
        px=14,
        color=PRIMARY,
        align="right",
        valign="middle",
    )


def card(slide: Slide, x, y, w, h, title, body, title_px=24, body_px=19, fill=PALE):
    slide.rect(x, y, w, h, fill=fill, line=LINE, radius=True)
    slide.text(
        x + 20,
        y + 16,
        w - 40,
        34,
        title,
        px=title_px,
        color=PRIMARY,
        bold=True,
        valign="middle",
    )
    slide.rect(x + 20, y + 56, w - 40, 1, fill=LINE)
    slide.text(
        x + 20, y + 68, w - 40, h - 84, body, px=body_px, color=TEXT, line_spacing=1.28
    )


def build_slides() -> list[Slide]:
    slides: list[Slide] = []

    # 1 Cover
    s = Slide(1)
    s.rect(0, 0, 1280, 720, fill=WHITE)
    s.rect(0, 0, 28, 720, fill=PRIMARY)
    s.text(
        80,
        96,
        900,
        36,
        "课程报告答辩 · 2024 级",
        px=20,
        color=PRIMARY,
        bold=True,
        valign="middle",
    )
    s.text(
        80,
        160,
        1060,
        126,
        "预调优 MLP 与梯度提升树\n在表格数据上的可比性复现",
        px=52,
        color=TEXT,
        bold=True,
        line_spacing=1.1,
    )
    s.text(
        82,
        304,
        1020,
        44,
        "Better by Default · Reproduction and Evaluation",
        px=24,
        color=MUTED,
        font="Arial",
        valign="middle",
    )
    s.rect(80, 372, 1120, 2, fill=PRIMARY)
    s.text(
        80,
        408,
        560,
        150,
        "汇报人：区颖欣\n学号：202425330217\n班级：24 数科 2 班",
        px=22,
        color=TEXT,
        line_spacing=1.45,
    )
    s.text(
        650,
        408,
        550,
        150,
        "课程：数据分析与数据挖掘实践\n版本：v1.0.0\n日期：2026 年 12 月",
        px=22,
        color=TEXT,
        line_spacing=1.45,
    )
    s.text(
        80,
        640,
        1120,
        36,
        "完整证据见仓库与提交包：代码 / 配置 / 原始结果 / 图表脚本 / 报告",
        px=18,
        color=FAINT,
        valign="middle",
    )
    slides.append(s)

    # 2 Agenda
    s = Slide(2)
    header(s, "指导书 9.4", "按四段结构控制在 5–8 分钟", 2)
    rows = [
        ("1–1.5 分钟", "论文问题与核心主张", "为什么值得复现，目标是什么"),
        ("1–1.5 分钟", "方法与复现范围", "核心模块、保留和缩减了什么"),
        ("2.5–3 分钟", "主结果与差异", "原文对照、多种子、差异诊断"),
        ("1–1.5 分钟", "深入分析与局限收获", "新发现、失败经验、下一步"),
    ]
    for i, (t, name, focus) in enumerate(rows):
        y = 152 + i * 100
        s.rect(
            60, y, 1160, 84, fill=PALE if i % 2 == 0 else WHITE, line=LINE, radius=True
        )
        s.rect(60, y, 140, 84, fill=PRIMARY, radius=True)
        s.text(
            60,
            y,
            140,
            84,
            t,
            px=22,
            color=WHITE,
            bold=True,
            align="center",
            valign="middle",
        )
        s.text(220, y, 420, 84, name, px=24, color=TEXT, bold=True, valign="middle")
        s.text(660, y, 530, 84, focus, px=20, color=MUTED, valign="middle")
    s.rect(60, 566, 1160, 74, fill=LIGHT, line=PRIMARY, radius=True)
    s.text(
        80,
        576,
        1120,
        54,
        "另备 9.3 现场检查：关键命令、配置对应、小规模复跑与独立评测；常见提问见后两页。",
        px=20,
        color=DARK,
        bold=True,
        valign="middle",
    )
    slides.append(s)

    # 3 Question and claim
    s = Slide(3)
    header(s, "9.4 · 1–1.5 分钟", "论文问题与核心主张", 3)
    card(
        s,
        60,
        152,
        560,
        370,
        "为什么值得复现",
        "原文主张：一套元调优默认超参，让 MLP 在基准分数上与 GBDT 可比，并在 CPU 上取得有利权衡。\n\n可证伪问题：不逐数据集调参，RealMLP-TD 的误差能否不高于三个默认 GBDT？\n\n复杂性在于：表格任务长期由 GBDT 主导，论文用 118 个数据集支持结论。",
        body_px=19,
    )
    card(
        s,
        660,
        152,
        560,
        370,
        "本文把它变成可判定判据",
        "C1 误差：同时低于 XGB 与 LGBM，相对 CatBoost 的劣势不超过 1 个标准差。\n\nC2 组件：逐项移除后误差是否上升，回答该组件在 TD 配置下是否必要。\n\nC3 时间：CPU 上的时间与精度位置是否更优。",
        body_px=19,
    )
    s.rect(60, 546, 1160, 94, fill=PRIMARY, radius=True)
    s.text(
        80,
        556,
        1120,
        74,
        "范围：2 个数据集 · 各 10 个 60/20/20 划分 · 单机 CPU · 原文强主张只在本样本上检验",
        px=21,
        color=WHITE,
        bold=True,
        valign="middle",
    )
    slides.append(s)

    # 4 Method and scope
    s = Slide(4)
    header(s, "9.4 · 1–1.5 分钟", "方法与复现范围：同划分、同预算、不调参", 4)
    s.rect(60, 152, 560, 430, fill=WHITE, line=LINE, radius=True)
    s.image("method_flow.png", 66, 158, 548, 418)
    s.text(
        60,
        590,
        560,
        50,
        "图：数据、预处理、划分、训练与评测的完整流程",
        px=16,
        color=MUTED,
        align="center",
        valign="middle",
    )
    card(
        s,
        660,
        152,
        560,
        128,
        "保留",
        "60/20/20、10 个随机划分；四个 TD 默认配置；训练 256 轮；分类错误率与回归 nRMSE 同口径比较。",
        body_px=18,
    )
    card(
        s,
        660,
        292,
        560,
        128,
        "缩减",
        "只取 2 个数据集；无 GPU；消融改为逐项移除；不重调学习率，因此不推断组件在其他配置下的作用。",
        body_px=18,
    )
    card(
        s,
        660,
        432,
        560,
        208,
        "实验计数与环境",
        "80 次主实验 + 18 次消融 + 6 次 E5 + 4 次冒烟 = 108 次拟合。\n\npytabkit 1.8.0；Python 3.12.5；Intel Core Ultra 5 125H，32 GB 内存，无 GPU。",
        body_px=18,
    )
    slides.append(s)

    # 5 Main results
    s = Slide(5)
    header(s, "9.4 · 2.5–3 分钟", "主结果：分类落后，回归最低", 5)
    s.rect(60, 152, 720, 318, fill=WHITE, line=LINE, radius=True)
    s.image("main_error.png", 66, 158, 708, 306)
    s.table(
        810,
        152,
        410,
        318,
        [150, 86, 86, 88],
        [
            ["指标", "RealMLP", "最优 GBDT", "差值"],
            ["分类错误率", "0.2086", "0.1968", "+0.0118"],
            ["回归 nRMSE", "0.1279", "0.1321", "−0.0042"],
            ["优势方向", "回归最低", "分类最优", "—"],
        ],
        font_px=17,
    )
    s.rect(60, 498, 1160, 142, fill=LIGHT, line=PRIMARY, radius=True)
    s.text(
        80,
        508,
        1120,
        122,
        "分类 10 个划分一个都没赢；回归对 CatBoost 10/10 全胜，对 XGB 仅 4/10。\n对 XGB 的领先 0.0042 约为自身标准差的 0.6 倍，属于噪声量级，因此不能写成稳定优势。",
        px=21,
        color=DARK,
        bold=True,
        line_spacing=1.35,
        valign="middle",
    )
    slides.append(s)

    # 6 Difference diagnosis
    s = Slide(6)
    header(s, "9.4 · 2.5–3 分钟", "差异诊断：管线等价，但协议与硬件不可混读", 6)
    s.rect(60, 152, 720, 264, fill=WHITE, line=LINE, radius=True)
    s.image("time_vs_error.png", 66, 158, 708, 252)
    s.table(
        810,
        152,
        410,
        264,
        [130, 280],
        [
            ["对照项", "结果"],
            ["分类排名", "4/4 与归档一致"],
            ["三个 GBDT 绝对差", "≤ 0.0005"],
            ["回归 LGBM", "+9.6%，排名 1→3"],
            ["CPU 训练时间", "7.2 至 98.2 倍"],
        ],
        font_px=17,
    )
    s.rect(60, 444, 1160, 196, fill=PALE, line=LINE, radius=True)
    s.text(
        80,
        456,
        1120,
        172,
        "归档数值用 70/9/21、3 个划分；原文正文 §2.2 与本项目同为 60/20/20、10 个划分。\n差异因此含协议、库版本与硬件因素；未做同协议重跑，不把正负号解释为复现优于或劣于原文。\n原文 §5.2 自述 Grinsztajn 分类弱于 CatBoost，本次同向负结果反而说明可重复。",
        px=19,
        color=TEXT,
        line_spacing=1.32,
        valign="middle",
    )
    slides.append(s)

    # 7 Analysis and limits
    s = Slide(7)
    header(s, "9.4 · 1–1.5 分钟", "深入分析与局限：组件作用随任务反转", 7)
    s.rect(60, 152, 720, 296, fill=WHITE, line=LINE, radius=True)
    s.image("ablation_error.png", 66, 158, 708, 284)
    card(
        s,
        810,
        152,
        410,
        86,
        "新发现",
        "分类侧缩放层必要、PBLD 不必要；回归侧相反。",
        title_px=21,
        body_px=17,
    )
    card(
        s,
        810,
        250,
        410,
        86,
        "失败经验",
        "CPU 时间—精度优势未复现，训练时间为 GBDT 的 7.2 至 98.2 倍。",
        title_px=21,
        body_px=17,
    )
    card(
        s,
        810,
        348,
        410,
        100,
        "下一步",
        "同协议重跑原文管线；扩展到更多数据集与类别特征。",
        title_px=21,
        body_px=17,
    )
    s.rect(60, 476, 1160, 164, fill=PRIMARY, radius=True)
    s.text(
        80,
        486,
        1120,
        144,
        "结论：实验管线复现成功；原文的强主张在本样本上只得到部分支持。\n可重复出现的负结果有证据价值，不等于复现失败。",
        px=22,
        color=WHITE,
        bold=True,
        line_spacing=1.35,
        valign="middle",
    )
    slides.append(s)

    # 8 Reproducibility check
    s = Slide(8)
    header(s, "9.3 可复现性现场检查", "关键命令、配置与结果一一对应", 8)
    card(
        s,
        60,
        152,
        370,
        478,
        "关键命令",
        "smoke --config configs/smoke.yaml\n\ntrain --config configs/default.yaml\n\nsummary --runs results/raw/runs.csv\n\nablation --config configs/ablation.yaml\n\n完整命令以 REPRODUCTION.md 为准。",
        title_px=22,
        body_px=17,
    )
    card(
        s,
        455,
        152,
        370,
        478,
        "配置对应结果",
        "smoke.yaml → E0：1 数据集、1 种子、4 轮\n\ndefault.yaml → E2/E3：2 数据集 × 4 模型 × 10 划分\n\nablation.yaml → E4-b：逐项移除\n\ne5.yaml → E5：TD 默认值对库默认值",
        title_px=22,
        body_px=17,
    )
    card(
        s,
        850,
        152,
        370,
        478,
        "小规模复跑与独立评测",
        "同一数据与模型流程：bank-marketing，data_id 44126，预处理和划分代码不变。\n\n实测 9.391 s；RealMLP 0.7821；三个 GBDT 0.7987 至 0.8025。\n\n独立评测从 runs.csv 重算指标，不复用训练阶段的输出。",
        title_px=22,
        body_px=17,
    )
    slides.append(s)

    # 9 Q&A
    s = Slide(9)
    header(s, "备份页", "常见提问：先答结论，再指出处", 9)
    qas = [
        (
            "为什么选这两个数据集？",
            "OpenML ID 固定、纯数值、低维、万级样本，单机 CPU 可完成；均属 Grinsztajn 基准。",
        ),
        (
            "哪个模块是核心贡献？",
            "没有新增算法；贡献是冻结判据与可审计复现。技术核心为缩放层、PBLD、NTP 与两项调度。",
        ),
        (
            "怎样保证基线公平？",
            "同一划分、同一指标、同一预算，四个模型都用 TD 默认值，不逐数据集调参。",
        ),
        (
            "最大差异是什么？",
            "时间 7.2 至 98.2 倍；回归 LGBM 相对差 +9.6%，需同协议重跑验证。",
        ),
        (
            "再给一周先验证什么？",
            "先按原文正文协议重跑管线，再扩展到更多数据集和带类别特征的任务。",
        ),
        (
            "你本人具体完成了什么？",
            "实验设计、脚本编写、运行、逐字核对、报告与答辩材料；AI 使用范围见 DECLARATION.md。",
        ),
    ]
    for i, (q, a) in enumerate(qas):
        col = i % 2
        row = i // 2
        x = 60 + col * 600
        y = 152 + row * 164
        s.rect(
            x, y, 560, 148, fill=PALE if row % 2 == 0 else WHITE, line=LINE, radius=True
        )
        s.text(
            x + 18, y + 12, 524, 34, q, px=21, color=PRIMARY, bold=True, valign="middle"
        )
        s.text(x + 18, y + 52, 524, 84, a, px=17, color=TEXT, line_spacing=1.28)
    slides.append(s)

    # 10 End
    s = Slide(10)
    s.rect(0, 0, 1280, 720, fill=PRIMARY)
    s.text(
        0,
        250,
        1280,
        110,
        "谢谢",
        px=76,
        color=WHITE,
        bold=True,
        align="center",
        valign="middle",
    )
    s.rect(440, 390, 400, 2, fill=WHITE)
    s.text(
        0,
        430,
        1280,
        120,
        "完整证据：v1.0.0 · 提交包 · results/summary/*.csv\n可复现命令：REPRODUCTION.md",
        px=23,
        color=WHITE,
        align="center",
        line_spacing=1.45,
        valign="middle",
    )
    slides.append(s)

    return slides


def build_package(slides: list[Slide]):
    if os.path.exists(OUT):
        os.remove(OUT)
    slide_overrides = []
    presentation_rels = [
        f'<Relationship Id="rId1" Type="{RELS["master"]}" Target="slideMasters/slideMaster1.xml"/>'
    ]
    sld_ids = []
    for i in range(len(slides)):
        rid = f"rId{i + 2}"
        slide_overrides.append(
            f'<Override PartName="/ppt/slides/slide{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        )
        presentation_rels.append(
            f'<Relationship Id="{rid}" Type="{RELS["slide"]}" Target="slides/slide{i + 1}.xml"/>'
        )
        sld_ids.append(f'<p:sldId id="{256 + i}" r:id="{rid}"/>')
    presentation_rels.append(
        f'<Relationship Id="rId{len(slides) + 2}" Type="{RELS["theme"]}" Target="theme/theme1.xml"/>'
    )
    presentation = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:presentation xmlns:a="{NS["a"]}" xmlns:r="{NS["r"]}" xmlns:p="{NS["p"]}" saveSubsetFonts="1">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f"<p:sldIdLst>{''.join(sld_ids)}</p:sldIdLst>"
        '<p:sldSz cx="12192000" cy="6858000" type="screen16x9"/>'
        '<p:notesSz cx="6858000" cy="9144000"/>'
        "</p:presentation>"
    )
    pres_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(presentation_rels)
        + "</Relationships>"
    )
    master_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{RELS["layout"]}" Target="../slideLayouts/slideLayout1.xml"/>'
        f'<Relationship Id="rId2" Type="{RELS["theme"]}" Target="../theme/theme1.xml"/>'
        "</Relationships>"
    )
    layout_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{RELS["master"]}" Target="../slideMasters/slideMaster1.xml"/>'
        "</Relationships>"
    )
    titles = "".join(f"<vt:lpstr>第 {i + 1} 页</vt:lpstr>" for i in range(len(slides)))
    app_xml = APP.format(
        n=len(slides),
        titles=f'<vt:vector size="{len(slides)}" baseType="lpstr">{titles}</vt:vector>',
    )

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr(
            "[Content_Types].xml",
            CONTENT_TYPES.format(slides="\n  ".join(slide_overrides)),
        )
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("docProps/core.xml", CORE)
        z.writestr("docProps/app.xml", app_xml)
        z.writestr("ppt/presentation.xml", presentation)
        z.writestr("ppt/_rels/presentation.xml.rels", pres_rels)
        z.writestr("ppt/slideMasters/slideMaster1.xml", SLIDE_MASTER)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", master_rels)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", SLIDE_LAYOUT)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", layout_rels)
        z.writestr("ppt/theme/theme1.xml", THEME)
        for i, slide in enumerate(slides, start=1):
            sx, rx = slide.xml()
            z.writestr(f"ppt/slides/slide{i}.xml", sx)
            z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", rx)
        for f in sorted(os.listdir(ASSETS)):
            if f.lower().endswith(".png"):
                z.write(os.path.join(ASSETS, f), f"ppt/media/{f}")


def validate(path: str):
    import xml.etree.ElementTree as ET

    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        if bad:
            raise RuntimeError(f"bad zip member: {bad}")
        for name in z.namelist():
            if name.endswith(".xml") or name.endswith(".rels"):
                ET.fromstring(z.read(name))
        names = z.namelist()
        required = [
            "[Content_Types].xml",
            "ppt/presentation.xml",
            "ppt/slides/slide1.xml",
            "ppt/slides/slide10.xml",
            "ppt/media/main_error.png",
        ]
        for r in required:
            if r not in names:
                raise RuntimeError(f"missing {r}")
    print(f"OK: {path}")
    print(
        f"slides: {len([n for n in names_glob(path) if n.startswith('ppt/slides/slide')])}"
    )
    print(f"size: {os.path.getsize(path) / 2**20:.2f} MB")


def names_glob(path: str):
    with zipfile.ZipFile(path) as z:
        return z.namelist()


if __name__ == "__main__":
    slides = build_slides()
    build_package(slides)
    validate(OUT)
