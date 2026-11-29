"""Exercise real MLX-LM streaming with a zero-logit dummy, no model weights."""
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
from mlx_lm import stream_generate
from mlx_lm.sample_utils import make_sampler
from transformers import AutoTokenizer

from experiments.exp040_generated_answers import MODEL, REVISION
from src.verification.finite_json_choice import (
    checked_sequences, completed_choice, make_mlx_logits_processor,
)


class ZeroLogitModel(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.layers = []
        self.vocab_size = vocab_size

    def __call__(self, tokens, cache=None):
        return mx.zeros((tokens.shape[0], tokens.shape[1], self.vocab_size))


def smoke():
    cache = (Path.home()/'.cache/huggingface/hub'/
             ('models--'+MODEL.replace('/','--'))/'snapshots'/REVISION)
    tokenizer = AutoTokenizer.from_pretrained(str(cache), local_files_only=True)
    texts = [
        '{"label":"INSUFFICIENT","sentence_index":null,"source_id":null}',
        '{"label":"SUPPORT","sentence_index":0,"source_id":"D1"}',
    ]
    sequences = checked_sequences(texts,
        lambda text: tokenizer.encode(text, add_special_tokens=False))
    chat = tokenizer.apply_chat_template(
        [{'role': 'user', 'content': 'Choose one complete JSON answer.'}],
        tokenize=False, add_generation_prompt=True)
    prompt = tokenizer.encode(chat,
        add_special_tokens=not chat.startswith(tokenizer.bos_token))
    processor = make_mlx_logits_processor(len(prompt), sequences,
                                           tokenizer.eos_token_id)
    chunks, ids, final = [], [], None
    for chunk in stream_generate(
            ZeroLogitModel(tokenizer.vocab_size), tokenizer, prompt=prompt,
            max_tokens=64, sampler=make_sampler(temp=0.0),
            logits_processors=[processor], prefill_step_size=8):
        chunks.append(chunk.text)
        if chunk.finish_reason != 'stop':
            ids.append(chunk.token)
        final = chunk
    if (final is None or final.finish_reason != 'stop'
            or not completed_choice(ids, sequences)
            or ''.join(chunks) not in texts):
        raise ValueError('MLX-LM dummy streaming did not finish an exact JSON choice')
    return {'status': 'passed', 'prompt_tokens': len(prompt),
            'generated_tokens_including_eos': final.generation_tokens,
            'model_weights_loaded': False}


def main():
    report = smoke()
    print('MLX-LM chunked prefill and post-EOS lookahead smoke passed; '
          f'model weights loaded: {report["model_weights_loaded"]}')


if __name__ == '__main__':
    main()
