if __name__ == '__main__':
    from ultralytics import YOLO
    model = YOLO('yolov8n.pt')
    model.train(data='coco128.yaml', epochs=5, imgsz=640, project='runs', name='coco_demo', workers=0)
