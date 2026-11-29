"""Development-only token constraints for a finite set of complete JSON texts.

This is a small building block for closed-choice model outputs. It cannot
constrain arbitrary strings or the existing open-ended V3 extraction schema.
"""
import json


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate JSON key: {key}')
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError(f'Nonstandard JSON constant: {value}')


def checked_sequences(texts, encode):
    """Encode complete JSON alternatives and reject ambiguous tokenization."""
    if not isinstance(texts, (list, tuple)) or not texts:
        raise ValueError('At least one complete JSON alternative is required')
    sequences = []
    for text in texts:
        if not isinstance(text, str) or not text:
            raise ValueError('JSON alternatives must be nonempty strings')
        json.loads(text, object_pairs_hook=_unique_pairs,
                   parse_constant=_invalid_constant)
        tokens = tuple(encode(text))
        if not tokens or any(type(token) is not int or token < 0 for token in tokens):
            raise ValueError('Encoder returned an empty or invalid token sequence')
        sequences.append(tokens)
    if len(set(sequences)) != len(sequences):
        raise ValueError('Different JSON texts have identical token sequences')
    return tuple(sequences)


def allowed_next_tokens(generated, sequences, eos_token_id):
    """Return legal next token IDs for this exact generated prefix."""
    prefix = tuple(generated)
    if type(eos_token_id) is not int or eos_token_id < 0:
        raise ValueError('A single nonnegative EOS token ID is required')
    allowed = set()
    for sequence in sequences:
        if sequence[:len(prefix)] != prefix:
            continue
        if len(prefix) == len(sequence):
            allowed.add(eos_token_id)
        else:
            allowed.add(sequence[len(prefix)])
    if not allowed:
        raise ValueError('Generated prefix is not a valid JSON alternative')
    return tuple(sorted(allowed))


def completed_choice(generated, sequences):
    """Require the entire generated token sequence to match one alternative."""
    return tuple(generated) in sequences


def make_mlx_logits_processor(prompt_token_count, sequences, eos_token_id):
    """Mask all tokens except exact-prefix continuations in MLX-LM generation.

    MLX-LM may process most prompt tokens in prefill chunks before the first
    logits-processor call. The first observed history is the remaining prompt
    tail; later histories append generated tokens to that same tail. The caller
    must pass the actual full tokenized chat prompt length, include room for
    EOS in max_tokens, and reject truncated outputs with completed_choice.
    This processor has no model or network side effect.
    """
    if type(prompt_token_count) is not int or prompt_token_count < 0:
        raise ValueError('Actual prompt token count required')
    if not sequences:
        raise ValueError('No allowed sequences')
    import mlx.core as mx
    prompt_tail = None

    def processor(tokens, logits):
        nonlocal prompt_tail
        if len(logits.shape) != 2 or logits.shape[0] != 1:
            raise ValueError('Expected one batch item')
        history = tokens.tolist()
        if prompt_tail is None:
            if not 1 <= len(history) <= prompt_token_count:
                raise ValueError('First MLX history is not a prompt tail')
            prompt_tail = tuple(history)
        if tuple(history[:len(prompt_tail)]) != prompt_tail:
            raise ValueError('MLX prompt tail changed during generation')
        generated = tuple(history[len(prompt_tail):])
        if generated and generated[-1] == eos_token_id and completed_choice(
                generated[:-1], sequences):
            # MLX-LM computes one lookahead after EOS before its streaming
            # wrapper observes that EOS and stops. Keep this unseen step safe.
            allowed = (eos_token_id,)
        else:
            allowed = allowed_next_tokens(generated, sequences, eos_token_id)
        if allowed[-1] >= logits.shape[1]:
            raise ValueError('Allowed token exceeds model vocabulary')
        mask = mx.full(logits.shape, -1e9, dtype=logits.dtype)
        mask[0, list(allowed)] = 0
        return logits + mask

    return processor
