"""External paired-mount validation on synchronized KITTI raw colour stereo drives.

Pass a KITTI raw root in the standard layout. --download retrieves only the
selected frames from the official archives. Raw files stay in the local cache.
"""
import argparse
import binascii
from concurrent.futures import ThreadPoolExecutor
import io
import json
from pathlib import Path
import struct
import sys
import time
import urllib.request
import zipfile
import zlib

import numpy as np
from PIL import Image

from heldout_rgb import project
sys.path.insert(0, str(Path(__file__).resolve().parent / "analysis"))
from reuse import surface_mask

BASE = "https://s3.eu-central-1.amazonaws.com/avg-kitti/raw_data/"
DATE = "2011_09_26"
DRIVES = ("0005", "0013", "0091")
FRAMES = tuple(range(0, 80, 10))


def fetch(url, interval=None):
    headers = {} if interval is None else {"Range": "bytes=" + interval}
    address = url if interval is None else url + "?part=" + interval
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(address, headers=headers), timeout=65) as response:
                if interval and response.status != 206:
                    raise ValueError("Archive server did not support HTTP ranges")
                return response.read(), response.headers.get("Content-Range", "")
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def prepare(root):
    calibs = ("calib_cam_to_cam.txt", "calib_velo_to_cam.txt")
    if not all((root / DATE / n).exists() for n in calibs):
        raw, _ = fetch(BASE + DATE + "_calib.zip")
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            for n in calibs:
                dest = root / DATE / n
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(archive.read(f"{DATE}/{n}"))
    for drive in DRIVES:
        name = f"{DATE}_drive_{drive}"
        url = BASE + f"{name}/{name}_sync.zip"
        tail, content_range = fetch(url, "-65536")
        end = tail.rfind(b"PK\x05\x06")
        _, _, _, count, _, length, start, _ = struct.unpack_from("<4s4H2LH", tail, end)
        total = int(content_range.split("/")[-1])
        index = tail[start-(total-len(tail)):start-(total-len(tail))+length] if start >= total-len(tail) else fetch(url,f"{start}-{start+length-1}")[0]
        # zipfile adjusts the central-directory offsets if only the directory is supplied.
        with zipfile.ZipFile(io.BytesIO(index + tail[end:])) as listing:
            entries = {i.filename:i for i in listing.infolist()}
        assert len(entries) == count
        def member(path):
            dest = root / path
            info = entries[path]
            if dest.exists() and binascii.crc32(dest.read_bytes()) == info.CRC:
                return
            offset = info.header_offset + start
            # Include room for the local filename and extra fields. Clip at EOF.
            last = min(total-1,offset + 30 + len(path.encode()) + 65535 + info.compress_size)
            data, _ = fetch(url, f"{offset}-{last}")
            if data[:4] != b"PK\x03\x04":
                raise ValueError(f"Invalid local header for {path}")
            name_size, extra = struct.unpack_from("<HH",data,26)
            pos = 30 + name_size + extra
            if data[30:30+name_size].decode() != path:
                raise ValueError(f"Wrong member for {path}")
            payload = data[pos:pos+info.compress_size]
            raw = zlib.decompress(payload,-15) if info.compress_type == zipfile.ZIP_DEFLATED else payload
            if len(raw) != info.file_size or binascii.crc32(raw) != info.CRC:
                raise ValueError(f"Checksum mismatch for {path}")
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(raw)
        names = [f"{DATE}/{name}_sync/{folder}/data/{frame:010d}.{ext}" for frame in FRAMES
                 for folder,ext in (("image_02","png"),("image_03","png"),("velodyne_points","bin"))]
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(member,names))
        print("Prepared drive",drive,flush=True)


def calibration(path):
    result = {}
    for line in path.read_text().splitlines():
        key, _, value = line.partition(":")
        if key != "calib_time" and value.strip():
            result[key] = np.asarray(value.split(),dtype=float)
    return result


def evaluate(root):
    cam = calibration(root/DATE/"calib_cam_to_cam.txt")
    velo = calibration(root/DATE/"calib_velo_to_cam.txt")
    poses = []
    for camera in ("02","03"):
        projection = cam["P_rect_"+camera].reshape(3,4)
        intrinsic = projection[:,:3]
        translation = np.linalg.solve(intrinsic, projection[:,3])
        pose = np.eye(4)
        rect = cam["R_rect_00"].reshape(3,3)
        pose[:3,:3] = rect @ velo["R"].reshape(3,3)
        pose[:3,3] = rect @ velo["T"] + translation
        width,height = cam["S_rect_"+camera].astype(int)
        poses.append(dict(pose=pose, K=intrinsic.flatten(), width=int(width),
                          height=int(height), distortion=[0]*5))
    baseline = float(np.linalg.norm(poses[0]["pose"][:3,3]-poses[1]["pose"][:3,3]))
    rows = []
    for drive in DRIVES:
        folder=root/DATE/f"{DATE}_drive_{drive}_sync"
        for frame in FRAMES:
            stem=f"{frame:010d}"
            points=np.fromfile(folder/"velodyne_points/data"/(stem+".bin"),dtype="<f4").reshape(-1,4)[:,:3]
            images=[]
            projected=[]
            coarse=[]
            for camera,model in zip(("02","03"),poses):
                with Image.open(folder/f"image_{camera}/data"/(stem+".png")) as image:
                    assert image.size==(model["width"],model["height"])
                    images.append(np.array(image.convert("RGB"),dtype=np.int16).reshape(-1,3))
                    projected.append(project(points,model,image.size))
                    k=model["K"]
                    pinhole=dict(fx=k[0],fy=k[4],cx=k[2],cy=k[5],W=model["width"],H=model["height"])
                    coarse.append(surface_mask(points,pinhole,model["pose"],nx=480,ny=270,dil=2,tol=.05,floor=.40))
            for target in range(2):
                source=1-target
                tv,tp,_=projected[target]
                sv,sp,_=projected[source]
                assert poses[target]["K"][0] <= poses[source]["K"][0]
                valid=tv & sv
                truth=images[target][tp[valid]]
                warped=images[source][sp[valid]]
                direct=images[source][tp[valid]]
                rows.append(dict(drive=drive,frame=frame,target=("left","right")[target],
                                 raster=poses[target]["width"]*poses[target]["height"],
                                 proxy_target=int(coarse[target].sum()),
                                 proxy_supported=int((coarse[target]&coarse[source]).sum()),
                                 anchors=int(tv.sum()),supported=int(valid.sum()),
                                 absolute_error=int(np.abs(warped-truth).sum()),
                                 same_pixel_error=int(np.abs(direct-truth).sum())))
    return dict(dataset="KITTI Raw synchronized and rectified colour stereo",date=DATE,
                baseline_m=baseline,rows=rows)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",required=True,type=Path)
    cli.add_argument("--download",action="store_true")
    cli.add_argument("--output",required=True,type=Path)
    args=cli.parse_args()
    if args.download:
        prepare(args.root)
    args.output.write_text(json.dumps(evaluate(args.root),indent=2)+"\n",encoding="utf-8")
