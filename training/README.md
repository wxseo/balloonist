# 私有云训练

训练环境与 Web 运行环境隔离。推荐在企业私有云 NVIDIA GPU 主机中使用 PaddleX 官方 GPU 镜像和与运行时一致的 PaddleX 版本。

## 数据

1. 在本地 CVAT 创建 `dimension_callout` 标签，并配置 `raw_text`、`normalized_text`、`subtype`、`source_family`、`review_status` 属性。
2. 每个框覆盖一条完整尺寸表达式，使用旋转矩形；上下偏差属于同一个框。
3. 导出 CVAT for images XML 后执行：

```bash
python scripts/convert_cvat_dataset.py \
  --cvat-xml private/cvat/annotations.xml \
  --images-dir private/cvat/images \
  --output-dir private/training/pilot-v1 \
  --dataset pilot-v1 --split train --source-family customer-a
```

合并各来源前执行 `scripts/validate_training_dataset.py`，任何来源族或重复图像跨集合都会使命令失败。

## 训练与对照

- 旋转检测：使用 `training/configs/ppyoloe_r_dimension_callout.yaml`，数据目录指向 `paddlex_rotated`。
- 水平框对照：使用 `training/configs/rtdetr_dimension_callout.yaml`，数据目录指向 `paddlex_horizontal`。
- 两者必须使用相同 train/validation 划分；test 集不得用于选阈值。
- OCR 只有在裁剪文字准确率低于 95% 且已积累 1000 个确认裁剪时才微调，标签位于 `paddleocr_recognition`。

评估后用 `scripts/record_training_run.py` 固化数据版本、Git 版本、配置、随机种子、指标和权重校验和。两组评估 JSON 均包含 `model`、`end_to_end_f1`、`rotated_recall`、`vertical_recall`、`cpu_ms` 后，可用 `scripts/compare_detector_runs.py` 执行既定选型规则。

训练完成后导出 inference 模型，并执行 `scripts/create_model_manifest.py`。把整个模型目录挂载到 Web 容器的 `/app/models/dimension-callout`，不要把权重提交 Git。
