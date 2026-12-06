from pptx import Presentation
from chart_statistics.presentation_loader import load_presentation

def test_load_presentation(tmp_path):
    path=tmp_path/"simple.pptx";prs=Presentation();slide=prs.slides.add_slide(prs.slide_layouts[6]);slide.shapes.add_textbox(0,0,1000000,200000).text="sample";prs.save(path)
    slides=load_presentation(path)
    assert len(slides)==1 and slides[0]["texts"][0]["text"]=="sample"
