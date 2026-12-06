"""Консольный сценарий обработки PowerPoint."""
from pathlib import Path
import argparse, logging, time, json
import cv2
from .config import load_config
from .logging_config import configure_logging
from .presentation_loader import load_presentation
from .detector import YoloDetector
from .ocr_engine import OcrEngine
from .chart_extractor import process_image
from .serializer import save_json
from .dataset.generator import generate_dataset
from .dataset.validation import validate_labels
from .training.train import train_model
from .experiments.runner import run_preprocessing_experiments
from .schemas import PresentationResult, SlideResult

logger=logging.getLogger(__name__)

def build_parser():
    parser=argparse.ArgumentParser(description="Распознавание составных столбчатых диаграмм в PPTX")
    parser.add_argument("--presentation",help="Путь к .pptx (по умолчанию презентация в корне проекта)")
    parser.add_argument("--config",default="configs/config.yaml")
    parser.add_argument("--experiments",action="store_true",help="Запустить эксперимент preprocessing")
    parser.add_argument("--generate-dataset",action="store_true",help="Создать синтетический YOLO dataset")
    parser.add_argument("--train",action="store_true",help="Обучить YOLO на dataset")
    parser.add_argument("--dataset-size",type=int,default=None,help="Число изображений на каждый split для быстрой генерации")
    parser.add_argument("--verbose",action="store_true")
    return parser

def main(argv=None) -> int:
    args=build_parser().parse_args(argv);configure_logging(args.verbose);cfg=load_config(args.config)
    report_root=Path(cfg["paths"]["reports"]); report_root.mkdir(parents=True,exist_ok=True)
    if args.generate_dataset:
        n=args.dataset_size or 60; stats=generate_dataset(cfg["paths"]["dataset"],n,max(1,n//3),max(1,n//3),cfg["dataset"]["seed"]);print(json.dumps(stats,ensure_ascii=False,indent=2));print(validate_labels(cfg["paths"]["dataset"]));return 0
    if args.train:
        best=train_model(Path(cfg["paths"]["dataset"])/"dataset.yaml",model_size=cfg["yolo"]["model_size"],epochs=cfg["yolo"]["epochs"],batch=cfg["yolo"]["batch"],imgsz=cfg["yolo"]["image_size"],device=cfg["yolo"]["device"]);print(f"Обученная модель: {best}");return 0
    presentation=Path(args.presentation or cfg["paths"]["presentation"])
    if not presentation.exists():
        candidates=list(Path.cwd().glob("*.pptx"))
        if len(candidates)==1:presentation=candidates[0]
        elif len(candidates)>1:logger.error("Найдено несколько .pptx. Укажите --presentation.");return 2
        else:logger.error("Презентация не найдена. Положите .pptx в корень проекта или укажите --presentation.");return 2
    start=time.perf_counter()
    try:slides=load_presentation(presentation)
    except Exception as exc:logger.error("Ошибка чтения презентации: %s",exc);return 2
    detector=YoloDetector(cfg["paths"]["model_weights"],cfg["yolo"]["confidence"],cfg["yolo"]["iou"],cfg["yolo"]["device"])
    ocr=OcrEngine(cfg["processing"].get("ocr_languages",["en","ru"])) if cfg["processing"].get("use_ocr_if_available",True) else OcrEngine([])
    results=[]; experiment_images=[]; charts_seen=0
    extracted_root=report_root/"extracted";extracted_root.mkdir(parents=True,exist_ok=True)
    for slide in slides:
        slide_result={"slide_number":slide["slide_number"],"status":"success","charts":[],"warnings":[],"errors":[]};slide_dir=extracted_root/f"slide_{slide['slide_number']:03d}";slide_dir.mkdir(parents=True,exist_ok=True)
        try:
            # Native chart data is preserved separately and never passed off as CV prediction.
            for nc_idx,native in enumerate(slide["native_charts"],1):
                slide_result["charts"].append({"chart_id":f"slide_{slide['slide_number']}_native_{nc_idx}","slide_number":slide["slide_number"],"source_type":"native_chart","column_count":0,"segment_count":0,"columns":[],"native_data":native["data"],"detector":"not_run","ocr_engine":"not_run","warnings":["Нативные значения извлечены из структуры PowerPoint; CV-метрики для этого объекта не рассчитаны."]})
            for img_idx,img in enumerate(slide["images"],1):
                path=slide_dir/f"image_{img_idx}.{img['ext']}";path.write_bytes(img["blob"]);image=cv2.imread(str(path))
                if image is None:slide_result["warnings"].append(f"Не удалось декодировать изображение {path.name}");continue
                experiment_images.append(path)
                # Input pictures may be complete slide screenshots. They remain embedded_image sources.
                chart=process_image(image,slide["slide_number"],f"image_{img_idx}","embedded_image",report_root,detector,ocr)
                chart["image_path"]=str(path);slide_result["charts"].append(chart)
            if not slide["images"] and not slide["native_charts"]:slide_result["status"]="no_chart_candidate";slide_result["warnings"].append("На слайде нет нативной диаграммы или встроенного изображения-кандидата.")
        except Exception as exc:
            logger.exception("Ошибка на слайде %s",slide["slide_number"]);slide_result["status"]="partial_failure";slide_result["errors"].append(str(exc))
        charts_seen+=len(slide_result["charts"]);results.append(slide_result)
        if slide["slide_number"]%10==0:logger.info("Обработано слайдов: %s/%s",slide["slide_number"],len(slides))
    summary={"slides_processed":len(slides),"charts_found":charts_seen,"embedded_images_processed":sum(len(s["images"]) for s in slides),"native_charts_found":sum(len(s["native_charts"]) for s in slides),"charts_processed":sum(1 for s in results for c in s["charts"] if c.get("detector")!="failed"),"charts_failed":sum(1 for s in results for c in s["charts"] if c.get("detector")=="failed"),"columns_detected":sum(c.get("column_count",0) for s in results for c in s["charts"]),"segments_detected":sum(c.get("segment_count",0) for s in results for c in s["charts"])}
    payload={"schema_version":"1.0","presentation":str(presentation.resolve()),"processing_info":{"elapsed_seconds":round(time.perf_counter()-start,3),"yolo_available":detector.available,"yolo_error":detector.error,"ocr_available":ocr.available,"ocr_error":ocr.error,"note":"Визуальная эвристика и YOLO разведены; эвристические результаты не являются предсказаниями YOLO. В приложенной презентации извлечено по встроенному изображению на слайд; изображение обработано как кандидат, точная ROI диаграммы не подтверждается отдельным детектором."},"slides":results,"summary":summary,"warnings":[],"errors":[]}
    save_json(payload,report_root/"results"/"presentation_results.json")
    # Compact CSV index for convenient review.
    import pandas as pd
    rows=[{"slide_number":s["slide_number"],"chart_id":c.get("chart_id"),"source_type":c.get("source_type"),"detector":c.get("detector"),"column_count":c.get("column_count",0),"segment_count":c.get("segment_count",0),"warnings":" | ".join(c.get("warnings",[]))} for s in results for c in s["charts"]]
    (report_root/"results").mkdir(parents=True,exist_ok=True);pd.DataFrame(rows,columns=["slide_number","chart_id","source_type","detector","column_count","segment_count","warnings"]).to_csv(report_root/"results"/"charts.csv",index=False)
    if args.experiments:run_preprocessing_experiments(experiment_images[:10],report_root)
    print(json.dumps({"presentation":str(presentation),"summary":summary,"results":str(report_root/"results"/"presentation_results.json"),"yolo_available":detector.available,"ocr_available":ocr.available},ensure_ascii=False,indent=2))
    return 0
