"""Detect the page outline, order its corners and rectify the image."""

import cv2
import numpy as np


def tim_khung_phieu(bien):
    """Return the largest valid four-corner outline on the Canny edge map."""
    if not isinstance(bien, np.ndarray) or bien.ndim != 2 or bien.dtype != np.uint8 or not bien.size:
        raise ValueError("Ảnh biên phải là ảnh một kênh uint8 có dữ liệu.")
    cac_vien, _ = cv2.findContours(bien, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for vien in sorted(cac_vien, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(vien) < bien.size / 4:
            break
        chu_vi = cv2.arcLength(vien, True)
        khung = cv2.approxPolyDP(vien, 0.02 * chu_vi, True)
        if len(khung) == 4 and cv2.isContourConvex(khung):
            return khung
    raise ValueError("Không tìm thấy khung phiếu có 4 góc.")


def sap_xep_goc(bon_goc):
    """Order a near-upright sheet's corners: top left, top right, bottom right, bottom left."""
    diem = np.asarray(bon_goc, dtype=np.float32)
    if diem.shape not in ((4, 2), (4, 1, 2)):
        raise ValueError("Cần bốn cặp tọa độ (x, y).")
    diem = diem.reshape(4, 2)
    if not np.isfinite(diem).all() or len(np.unique(diem, axis=0)) != 4:
        raise ValueError("Cần bốn góc hữu hạn và khác nhau.")
    dx, dy = (diem - diem.mean(axis=0)).T
    theo_vong = diem[np.argsort(np.arctan2(dy, dx))]
    tren_trai = np.argmin(theo_vong.sum(axis=1))
    return np.roll(theo_vong, -tren_trai, axis=0)


def align_sheet(anh, bon_goc):
    """Warp the sheet to a portrait image, 1200 pixels wide by 1700 high."""
    nguon = sap_xep_goc(bon_goc)
    if not cv2.isContourConvex(nguon):
        raise ValueError("Bốn góc phải tạo thành một tứ giác lồi.")
    rong, cao = 1200, 1700
    dich = np.float32([[0, 0], [rong - 1, 0], [rong - 1, cao - 1], [0, cao - 1]])
    ma_tran = cv2.getPerspectiveTransform(nguon, dich)
    return cv2.warpPerspective(anh, ma_tran, (rong, cao), borderMode=cv2.BORDER_REPLICATE)
