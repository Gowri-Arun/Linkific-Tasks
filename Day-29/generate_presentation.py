"""Create a dependency-free eight-slide PowerPoint handoff."""
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

OUT = Path(__file__).with_name("presentation.pptx")
SLIDES = [
    ("AgentCrashLab", ["AI Agent Reliability & Failure Evaluation Platform", "Day 29 | Project completion and demo preparation", "Controlled local failure fixtures. Not production reliability telemetry."]),
    ("1. Problem statement", ["Agent tool failures can be silent, malformed, or retried without a clear bound.", "Teams need repeatable evidence that a workflow detects, recovers from, or safely stops after a failure."]),
    ("2. Proposed solution", ["A local reliability lab that injects deterministic failures into a bounded tool workflow.", "Interactive dashboard: configure a case, inspect structured trace events, and compare baseline with reviewed behavior."]),
    ("3. Product demonstration", ["Choose normal, timeout, tool failure, or invalid response.", "Set recoverable versus persistent and a maximum retry count.", "Run the real Day-28 simulator and inspect status, duration, timeline, and JSON logs."]),
    ("4. System architecture", ["Browser dashboard -> FastAPI validation/API -> Day-28 FailureSimulator -> structured events", "Evaluation endpoint -> Day-28 evaluator -> baseline/reviewed rows and metrics", "Implemented: local API, simulator, evaluator, CSV/JSON export. Proposed: durable trace store."]),
    ("5. Failure simulation and recovery", ["Scenario controls failure type, injected failures before success, and retry limit.", "The simulator permits exactly max_retries + 1 attempts.", "Persistent failure ends with retries_exhausted instead of a false success."]),
    ("6. Evaluation methodology and results", ["16 deterministic scenarios per implementation, 32 rows total.", "Baseline v1: 25.0% correctness | 0.0% recovery | 66.7% graceful termination.", "Reviewed: 100.0% across these controlled fixtures.", "Success requires a valid structured response."]),
    ("7. Challenges, limitations, future", ["Current scope: one synchronous synthetic tool, in-memory history, no external model or service.", "Next: durable redacted traces, real adapters, cancellation, error-specific retries, concurrency and auth.", "Demo takeaway: reliable behavior begins with observable, repeatable failure evidence."]),
]

def slide_xml(title, bullets):
    lines = [title] + bullets
    shapes = []
    for index, text in enumerate(lines):
        y = 850000 if index == 0 else 2100000 + (index - 1) * 780000
        size = 300000 if index == 0 else 180000
        color = "55D89B" if index == 0 else "EAF0F6"
        shapes.append(f'''<p:sp><p:nvSpPr><p:cNvPr id="{index+2}" name="Text {index+1}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="900000" y="{y}"/><a:ext cx="10400000" cy="600000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="{size}" b="{1 if index == 0 else 0}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:rPr><a:t>{escape(text)}</a:t></a:r></a:p></p:txBody></p:sp>''')
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="0B0D10"/></a:solidFill></p:bgPr></p:bg><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{''.join(shapes)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'''

with ZipFile(OUT, "w", ZIP_DEFLATED) as deck:
    deck.writestr("[Content_Types].xml", '''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>''' + ''.join(f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' for i in range(1, 9)) + '</Types>')
    deck.writestr("_rels/.rels", '''<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/></Relationships>''')
    ids = ''.join(f'<p:sldId id="{255+i}" r:id="rId{i}"/>' for i in range(1, 9))
    deck.writestr("ppt/presentation.xml", f'''<?xml version="1.0"?><p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldMasterIdLst/><p:sldIdLst>{ids}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000" type="wide"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>''')
    deck.writestr("ppt/_rels/presentation.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>' for i in range(1, 9)) + '</Relationships>')
    for number, (title, bullets) in enumerate(SLIDES, 1):
        deck.writestr(f"ppt/slides/slide{number}.xml", slide_xml(title, bullets))
