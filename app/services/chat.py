import time
import threading
from app.core.errors import AppError

class ChatService:
    def __init__(self, settings, store, provider):
        self.settings, self.store, self.provider = settings, store, provider
        self.slots = threading.BoundedSemaphore(settings.max_concurrent_generations)

    def prepare(self, owner, request):
        revision, previous = self.store.snapshot(owner, request.session_id, self.settings.memory_max_turns-1)
        messages = [{"role":"system","content":self.settings.system_prompt}, *previous,
                    {"role":"user","content":request.message}]
        return revision, messages

    def events(self, owner, request, prepared):
        if not self.slots.acquire(blocking=False):
            raise AppError("busy", "Server is busy. Please retry shortly.", 429)
        try:
            revision, messages = prepared
            start = time.perf_counter()
            ttft, parts, finish_reason = None, [], None
            usage = dict(prompt_tokens=None, completion_tokens=None, total_tokens=None)
            stream = self.provider.stream(messages,
                temperature=self.settings.temperature if request.temperature is None else request.temperature,
                max_tokens=request.max_tokens or self.settings.max_completion_tokens)
            try:
                for delta in stream:
                    if delta.text:
                        if ttft is None: ttft = time.perf_counter()-start
                        parts.append(delta.text)
                        yield {"type":"delta","text":delta.text}
                    if delta.finish_reason: finish_reason = delta.finish_reason
                    for k in usage:
                        if getattr(delta,k) is not None: usage[k] = getattr(delta,k)
            finally:
                close = getattr(stream,"close",None)
                if close: close()
            answer = "".join(parts)
            if not answer.strip():
                raise AppError("empty_response","Model returned no final answer. Increase max tokens and retry.",502)
            if finish_reason not in (None, "stop", "length"):
                raise AppError("incomplete_response","Model did not return a complete text response.",502)
            self.store.append_turn(owner, request.session_id, revision, request.message, answer, self.settings.groq_model)
            yield {"type":"done","session_id":request.session_id,"answer":answer,
                   "model":self.settings.groq_model,"latency_s":round(time.perf_counter()-start,3),
                   "ttft_s":round(ttft,3) if ttft is not None else None,"finish_reason":finish_reason,**usage}
        finally:
            self.slots.release()
