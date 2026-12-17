"""Private one-document worker for humanize.py. Only the MLX environment imports MLX."""
import json
from pathlib import Path
import sys


def generate(model, tokenizer, request, mx, stream_generate, sampler, processors):
    seed, limit, prompt_text = request
    mx.random.seed(seed)
    tokens = tokenizer.apply_chat_template(
        [{'role': 'user', 'content': prompt_text}], tokenize=True,
        add_generation_prompt=True, enable_thinking=False)
    parts = []
    last = None
    for last in stream_generate(model, tokenizer, prompt=tokens, max_tokens=limit,
                                sampler=sampler, logits_processors=processors):
        parts.append(last.text)
    if last is None or last.finish_reason != 'stop':
        return ''
    result = ''.join(parts)
    return result.strip() if '--paragraphs' in sys.argv[2:] else ' '.join(result.split())


def main():
    import mlx.core as mx
    from mlx_lm import load, stream_generate
    from mlx_lm.sample_utils import make_logits_processors, make_sampler

    path = Path(sys.argv[1]).resolve(strict=True)
    requests = json.load(sys.stdin)
    model, tokenizer = load(str(path))
    sampler = make_sampler(temp=0.7, top_p=0.8, top_k=20)
    answers = [generate(model, tokenizer, request, mx, stream_generate, sampler,
                        make_logits_processors(presence_penalty=1.5)) for request in requests]
    json.dump(answers, sys.stdout)


if __name__ == '__main__':
    main()
