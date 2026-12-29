"""Read single files out of a remote ZIP with HTTP range requests, so whole archives are not downloaded."""
import io
import urllib.request
import zipfile


class HttpFile(io.RawIOBase):
    def __init__(self, url, block=1 << 18):
        self.url, self.pos, self.block, self.cache = url, 0, block, {}
        with self._get("bytes=0-0") as r:
            self.size = int(r.headers["Content-Range"].split("/")[1])

    def _get(self, rng):
        return urllib.request.urlopen(urllib.request.Request(
            self.url, headers={"Range": rng, "User-Agent": "price-research/0.1"}), timeout=60)

    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off + (0, self.pos, self.size)[whence]
        return self.pos

    def read(self, n=-1):
        end = self.size if n < 0 else min(self.size, self.pos + n)
        out = bytearray()
        while self.pos < end:
            b = self.pos // self.block
            if b not in self.cache:
                a = b * self.block
                with self._get(f"bytes={a}-{min(self.size, a + self.block) - 1}") as r:
                    self.cache = {b: r.read()}
            part = self.cache[b][self.pos % self.block:][:end - self.pos]
            out += part
            self.pos += len(part)
        return bytes(out)


def open_day(day):
    return zipfile.ZipFile(HttpFile(f"https://api.cijene.dev/v0/archive/{day}.zip"))
