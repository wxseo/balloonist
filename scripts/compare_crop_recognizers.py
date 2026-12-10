"""Run each recognizer in its own environment; compare identical reviewed line crops."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter


def normalized(text):
    return ''.join(text.replace('Ø', '⌀').replace('Φ', '⌀').replace('−', '-').split())


def edit_distance(first, second):
    previous = list(range(len(second) + 1))
    for i, char in enumerate(first, 1):
        current = [i]
        for j, other in enumerate(second, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j-1] + (char != other)))
        previous = current
    return previous[-1]


def metrics(rows):
    return {
        'count': len(rows),
        'normalized_exact_accuracy': sum(not r.get('error') and normalized(r['truth']) == normalized(r['text']) for r in rows) / len(rows),
        'character_error_rate': sum(edit_distance(normalized(r['truth']), normalized(r['text'])) for r in rows) / sum(len(normalized(r['truth'])) for r in rows),
        'failures': sum(bool(r.get('error')) for r in rows),
    }


def load_samples(path):
    samples = json.loads(path.read_text(encoding='utf-8'))
    seen = set()
    if not isinstance(samples, list) or not samples:
        raise ValueError('Manifest must contain reviewed crops.')
    for sample in samples:
        if sample['id'] in seen or not normalized(sample['text']):
            raise ValueError('Each crop needs a unique id and nonempty reviewed text.')
        seen.add(sample['id'])
        image = (path.parent / sample['image']).resolve()
        sample['image_sha256'] = sha256(image.read_bytes()).hexdigest()
        sample['image_path'] = str(image)
    return samples


def model_hash(path):
    digest = sha256()
    files = sorted(p for p in path.rglob('*') if p.is_file()) if path.is_dir() else [path, path.with_suffix('.txt')]
    for file in files:
        digest.update(file.name.encode())
        with file.open('rb') as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b''):
                digest.update(chunk)
    return digest.hexdigest()


def run(args):
    samples = load_samples(args.manifest)
    weights = args.weights.resolve()
    if not weights.exists():
        raise ValueError('Local model weights are required.')
    alphabet = None
    if args.engine == 'edocr2':
        if args.edocr_root is None or not weights.is_file():
            raise ValueError('edocr2 requires --edocr-root and a .keras weights file.')
        sys.path.insert(0, str(args.edocr_root.resolve()))
        from edocr2.keras_ocr.recognition import Recognizer
        from PIL import Image
        import numpy as np
        alphabet = weights.with_suffix('.txt').read_text().splitlines()[0].strip()
        model = Recognizer(alphabet=alphabet, weights=None)
        model.model.load_weights(str(weights))
        def recognize(path):
            with Image.open(path) as image:
                return model.recognize(image=np.asarray(image.convert('RGB')))
    else:
        if not weights.is_dir():
            raise ValueError('Paddle requires a local inference model directory.')
        from paddleocr import TextRecognition
        model = TextRecognition(model_dir=str(weights), model_name=args.model_name, device=args.device)
        def recognize(path):
            result = model.predict(path)
            if len(result) != 1:
                raise ValueError('Expected one text-line prediction per crop.')
            return str(result[0]['rec_text'])
    rows = []
    for sample in samples:
        started = perf_counter()
        error = None
        try:
            text = recognize(sample['image_path'])
        except Exception as exc:
            text, error = '', type(exc).__name__
        row = {'id': sample['id'], 'kind': sample.get('kind', 'dimension'),
               'truth': sample['text'], 'text': text, 'error': error,
               'image_sha256': sample['image_sha256'],
               'duration_ms': round((perf_counter()-started)*1000, 2)}
        if alphabet is not None:
            row['unsupported_truth_characters'] = sorted(set(sample['text']) - set(alphabet) - set(' \n'))
        rows.append(row)
    report = {'engine': args.engine, 'model_sha256': model_hash(weights),
              'model_name': args.model_name if args.engine == 'paddle' else weights.name,
              'metrics': metrics(rows), 'rows': rows,
              'by_kind': {kind: metrics([r for r in rows if r['kind'] == kind]) for kind in sorted({r['kind'] for r in rows})}}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')


def compare(first, second):
    def identity(report):
        rows = report['rows']
        if len({r['id'] for r in rows}) != len(rows):
            raise ValueError('Duplicate crop ids in report.')
        return {r['id']: (r['image_sha256'], r['truth'], r['kind']) for r in rows}
    if identity(first) != identity(second):
        raise ValueError('Reports must use identical crops, labels and categories.')
    return [{'engine': r['engine'], 'model_sha256': r['model_sha256'],
             'metrics': metrics(r['rows'])} for r in (first, second)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    runner = commands.add_parser('run')
    runner.add_argument('--engine', choices=['paddle', 'edocr2'], required=True)
    runner.add_argument('--manifest', type=Path, required=True)
    runner.add_argument('--weights', type=Path, required=True)
    runner.add_argument('--edocr-root', type=Path)
    runner.add_argument('--model-name', default='PP-OCRv5_mobile_rec')
    runner.add_argument('--device', default='cpu')
    runner.add_argument('--output', type=Path, required=True)
    comparer = commands.add_parser('compare')
    comparer.add_argument('reports', type=Path, nargs=2)
    args = parser.parse_args()
    if args.command == 'run':
        run(args)
    else:
        print(json.dumps(compare(*(json.loads(p.read_text()) for p in args.reports)), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
