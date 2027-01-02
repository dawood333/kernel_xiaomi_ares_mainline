#!/usr/bin/env python3
"""Repack an ares boot.img (header v2): new kernel and dtb, same ramdisk plus modules.

usage: mkboot.py <stock boot.img> <Image.gz> <dtb> <modules.load> <out.img> <module dir>...

Modules named in modules.load (and their dependencies) are loaded by init at
boot. All other .ko files are only placed in /lib/modules for manual insmod.
"""
import gzip, hashlib, io, pathlib, struct, sys

stock, image, dtb, loadlist, out = sys.argv[1:6]
d = pathlib.Path(stock).read_bytes()
assert d[:8] == b'ANDROID!', 'not an Android boot image'
ks, ka, rs, ra, ss, sa, tags, page, ver, osv = struct.unpack('<10I', d[8:48])
assert ver == 2, f'boot header v{ver}, expected v2'
pad = lambda b: b + bytes(-len(b) % page)
off = page + len(pad(bytes(ks)))
ramdisk = d[off:off + rs]
kernel = pathlib.Path(image).read_bytes()
dtbdata = pathlib.Path(dtb).read_bytes()

mods = {p.name: p for top in sys.argv[6:] for p in sorted(pathlib.Path(top).rglob('*.ko'))}


def deps(p):
    for field in p.read_bytes().split(b'\0'):
        if field.startswith(b'depends='):
            names = field[8:].decode()
            return [n for n in names.split(',') if n]
    return []


# modinfo uses '_' where the file name may use '-'
byname = {n[:-3].replace('-', '_'): n for n in mods}
depmap = {n: [byname[x.replace('-', '_')] for x in deps(p) if x.replace('-', '_') in byname]
          for n, p in mods.items()}


def closure(n, seen):
    for x in depmap[n]:
        if x not in seen:
            closure(x, seen)
            seen.append(x)
    return seen


order = []
for n in pathlib.Path(loadlist).read_text().split():
    if n not in mods:
        print('not built as a module, skipped:', n)
        continue
    for x in closure(n, []) + [n]:
        if x not in order:
            order.append(x)

cpio = io.BytesIO()
ino = [300000]


def add(name, mode, data=b''):
    ino[0] += 1
    n = name.encode() + b'\0'
    fields = [ino[0], mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(n), 0]
    cpio.write(b'070701' + b''.join(b'%08x' % f for f in fields) + n)
    cpio.write(bytes(-cpio.tell() % 4) + data)
    cpio.write(bytes(-cpio.tell() % 4))


add('lib', 0o40755)
add('lib/modules', 0o40755)
for n, p in mods.items():
    add(f'lib/modules/{n}', 0o100644, p.read_bytes())
add('lib/modules/modules.load', 0o100644, ''.join(f'{n}\n' for n in order).encode())
add('lib/modules/modules.load.recovery', 0o100644, ''.join(f'{n}\n' for n in order).encode())
add('lib/modules/modules.dep', 0o100644, ''.join(
    f'/lib/modules/{n}:' + ''.join(f' /lib/modules/{x}' for x in reversed(closure(n, []))) + '\n'
    for n in mods).encode())
add('TRAILER!!!', 0)
# the kernel unpacks concatenated gzip'd cpio archives one after the other
ramdisk += gzip.compress(cpio.getvalue(), 9, mtime=0)

cmdline = d[64:576].rstrip(b'\0') + b' androidboot.serialconsole=0'
head = bytearray(d[:1660])
struct.pack_into('<10I', head, 8, len(kernel), ka, len(ramdisk), ra, 0, sa, tags, page, ver, osv)
head[64:576] = cmdline.ljust(512, b'\0')
struct.pack_into('<IQIIQ', head, 1632, 0, 0, 1660, len(dtbdata), struct.unpack('<Q', d[1652:1660])[0])
sha = hashlib.sha1()
for blob in (kernel, ramdisk, b'', b'', dtbdata):
    sha.update(blob)
    sha.update(struct.pack('<I', len(blob)))
head[576:608] = sha.digest().ljust(32, b'\0')

img = pad(bytes(head)) + pad(kernel) + pad(ramdisk) + pad(dtbdata)
assert len(img) <= len(d), f'image {len(img)} larger than the boot partition {len(d)}'
pathlib.Path(out).write_bytes(img)
print(f'{out}: {len(img)} bytes, {len(mods)} modules, {len(order)} loaded at boot')
