"""Model backends.

LlamaCppBackend runs a real GGUF model with llama-cpp-python.
MockBackend produces synthetic output so the pipeline can be tested (and run in
CI) without downloading any model. Results from it are always marked synthetic.
"""
import random
import time


class LlamaCppBackend:
    def __init__(self, model_path, n_ctx=1024, n_threads=None, seed=0):
        self.model_path = str(model_path)
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self.seed = seed
        self._llm = None

    def load(self):
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise RuntimeError(
                "llama-cpp-python is not installed. See the Setup section of the README."
            ) from exc
        kwargs = dict(model_path=self.model_path, n_ctx=self.n_ctx,
                      seed=self.seed, verbose=False)
        if self.n_threads:
            kwargs["n_threads"] = self.n_threads
        self._llm = Llama(**kwargs)

    def stream(self, prompt, max_tokens):
        """Yield text chunks. Each chunk is roughly one token."""
        chunks = self._llm.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.0,
            stream=True,
        )
        for chunk in chunks:
            delta = chunk["choices"][0].get("delta", {})
            text = delta.get("content")
            if text:
                yield text

    def close(self):
        self._llm = None


def _wait(seconds):
    """Precise short delay.

    time.sleep() on Windows only wakes about every 15 ms, which makes a fast mock
    model (say 300 tokens/s = 3 ms per token) measure far too slow. Spinning on the
    clock is exact on every platform and fine for these tiny waits.
    """
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        pass


class MockBackend:
    """Synthetic backend: correct with probability `accuracy`, fixed speed."""

    is_mock = True

    def __init__(self, accuracy=0.8, tokens_per_sec=100.0, ttft_s=0.01,
                 memory_mb=0, oracle=None, seed=0):
        self.accuracy = accuracy
        self.tokens_per_sec = tokens_per_sec
        self.ttft_s = ttft_s
        self.memory_mb = memory_mb
        self.oracle = oracle or {}
        self._rng = random.Random(seed)
        self._ballast = None

    def load(self):
        if self.memory_mb:
            # Allocate and touch real memory so peak-RAM measurement has something to see.
            self._ballast = bytearray(b"\x01") * (int(self.memory_mb) * 1024 * 1024)

    def stream(self, prompt, max_tokens):
        _wait(self.ttft_s)
        correct = self.oracle.get(prompt)
        if correct is not None:
            if self._rng.random() < self.accuracy:
                yield correct
            else:
                yield self._rng.choice([c for c in "ABCD" if c != correct])
            return
        for _ in range(max_tokens):
            _wait(1.0 / self.tokens_per_sec)
            yield "word "

    def close(self):
        self._ballast = None
