# Brand Recognizer
import cv2, numpy as np
from typing import Dict, Any

BRAND_CATALOG = {
    'coca_cola': {'brand': 'Coca-Cola', 'name': 'Coca-Cola Original 500ml', 'category': 'Beverages', 'product_id': 'sku_cold_drinks', 'price': 'Rs 40.00 (.99)', 'icon': 'soda', 'shelf_id': 'shelf_drinks_1', 'tag': 'Signature Crimson Red Bottle/Can'},
    'pepsi': {'brand': 'Pepsi', 'name': 'Pepsi Cola Can 330ml', 'category': 'Beverages', 'product_id': 'sku_cold_drinks', 'price': 'Rs 35.00 (.75)', 'icon': 'soda', 'shelf_id': 'shelf_drinks_1', 'tag': 'Royal Blue Can / Bottle'},
    'sprite': {'brand': 'Sprite', 'name': 'Sprite Refreshing Lemon-Lime 500ml', 'category': 'Beverages', 'product_id': 'sku_cold_drinks', 'price': 'Rs 40.00 (.99)', 'icon': 'soda', 'shelf_id': 'shelf_drinks_1', 'tag': 'Emerald Green Citrus Bottle'},
    'bisleri': {'brand': 'Bisleri', 'name': 'Bisleri Natural Mineral Water 1L', 'category': 'Beverages', 'product_id': 'sku_cold_drinks', 'price': 'Rs 20.00 (.99)', 'icon': 'water', 'shelf_id': 'shelf_drinks_1', 'tag': 'Clear / Aqua Green Spring Water'},
    'amul_milk': {'brand': 'Amul Taaza', 'name': 'Amul Taaza Fresh Toned Milk 1L', 'category': 'Dairy', 'product_id': 'sku_milk_1l', 'price': 'Rs 66.00 (.49)', 'icon': 'milk', 'shelf_id': 'shelf_drinks_1', 'tag': 'Pure Dairy Milk Pack / Jug'},
    'lays': {'brand': 'Lays', 'name': 'Lays Classic Salted Potato Chips 50g', 'category': 'Snacks', 'product_id': 'sku_chips_potato', 'price': 'Rs 20.00 (.29)', 'icon': 'chips', 'shelf_id': 'Aisle_1_Snacks', 'tag': 'Golden Yellow Potato Chips Bag'},
    'kurkure': {'brand': 'Kurkure', 'name': 'Kurkure Masala Munch 85g', 'category': 'Snacks', 'product_id': 'sku_chips_potato', 'price': 'Rs 20.00 (.29)', 'icon': 'chips', 'shelf_id': 'Aisle_1_Snacks', 'tag': 'Fiery Orange Masala Snack Pouch'},
    'cadbury': {'brand': 'Cadbury', 'name': 'Cadbury Dairy Milk Silk Chocolate 150g', 'category': 'Confectionery', 'product_id': 'sku_chips_potato', 'price': 'Rs 85.00 (.49)', 'icon': 'chocolate', 'shelf_id': 'Aisle_1_Snacks', 'tag': 'Royal Purple Silk Chocolate Bar'},
    'kitkat': {'brand': 'KitKat', 'name': 'Nestle KitKat Crisp Wafers 4-Finger', 'category': 'Confectionery', 'product_id': 'sku_chips_potato', 'price': 'Rs 30.00 (.50)', 'icon': 'chocolate', 'shelf_id': 'Aisle_1_Snacks', 'tag': 'Crisp Chocolate Wafer Pack'},
    'bread': {'brand': 'Harvest Gold', 'name': 'Artisan Multigrain Bread 400g', 'category': 'Bakery', 'product_id': 'sku_bread_loaf', 'price': 'Rs 45.00 (.10)', 'icon': 'bread', 'shelf_id': 'Aisle_1_Snacks', 'tag': 'Whole Wheat Sliced Bread'},
    'apple': {'brand': 'Fresh Farm', 'name': 'Royal Gala Fresh Apples (Pack)', 'category': 'Produce', 'product_id': 'sku_bread_loaf', 'price': 'Rs 120.00 (.50)', 'icon': 'fruit', 'shelf_id': 'Aisle_1_Snacks', 'tag': 'Fresh Crisp Red Apples'},
    'smart_device': {'brand': 'Apple / Samsung', 'name': 'Smart Store Terminal Device', 'category': 'Electronics', 'product_id': 'sku_basmati_rice', 'price': 'Rs 14999 (.00)', 'icon': 'phone', 'shelf_id': 'Aisle_2_Grains', 'tag': 'Handheld Store Display Unit'}
}

class BrandProductClassifier:
    @staticmethod
    def classify_roi(roi: np.ndarray, coco_class: str = 'Item') -> Dict[str, Any]:
        if roi is None or roi.size == 0 or roi.shape[0] < 10 or roi.shape[1] < 10:
            return dict(BRAND_CATALOG['coca_cola'])
        h, w = roi.shape[:2]
        aspect_ratio = float(h) / max(1.0, float(w))
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        h_ch, s_ch, v_ch = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
        total = float(h * w)
        red_pct = np.count_nonzero(((h_ch < 10) | (h_ch > 168)) & (s_ch > 60) & (v_ch > 45)) / total
        blue_pct = np.count_nonzero((h_ch >= 98) & (h_ch <= 132) & (s_ch > 60) & (v_ch > 45)) / total
        green_pct = np.count_nonzero((h_ch >= 35) & (h_ch <= 85) & (s_ch > 50) & (v_ch > 40)) / total
        yellow_pct = np.count_nonzero((h_ch >= 18) & (h_ch <= 35) & (s_ch > 75) & (v_ch > 75)) / total
        orange_pct = np.count_nonzero((h_ch >= 10) & (h_ch <= 20) & (s_ch > 90) & (v_ch > 80)) / total
        purple_pct = np.count_nonzero((h_ch >= 128) & (h_ch <= 165) & (s_ch > 45) & (v_ch > 35)) / total
        white_pct = np.count_nonzero((s_ch < 45) & (v_ch > 140)) / total

        if purple_pct > 0.18:
            res = dict(BRAND_CATALOG['cadbury'])
            res['confidence'] = round(0.85 + (purple_pct * 0.14), 2)
            res['dominant_color'] = 'Purple'
            return res
        if orange_pct > 0.20 and aspect_ratio < 1.8:
            res = dict(BRAND_CATALOG['kurkure'])
            res['confidence'] = round(0.85 + (orange_pct * 0.14), 2)
            res['dominant_color'] = 'Orange'
            return res
        if yellow_pct > 0.20 and aspect_ratio < 1.8:
            res = dict(BRAND_CATALOG['lays'])
            res['confidence'] = round(0.85 + (yellow_pct * 0.14), 2)
            res['dominant_color'] = 'Golden Yellow'
            return res
        if green_pct > 0.20:
            res = dict(BRAND_CATALOG['sprite'])
            res['confidence'] = round(0.85 + (green_pct * 0.14), 2)
            res['dominant_color'] = 'Emerald Green'
            return res
        if blue_pct > 0.20:
            res = dict(BRAND_CATALOG['pepsi'])
            res['confidence'] = round(0.85 + (blue_pct * 0.14), 2)
            res['dominant_color'] = 'Royal Blue'
            return res
        if red_pct > 0.20:
            key = 'kitkat' if aspect_ratio < 1.2 else 'coca_cola'
            res = dict(BRAND_CATALOG[key])
            res['confidence'] = round(0.88 + (red_pct * 0.11), 2)
            res['dominant_color'] = 'Crimson Red'
            return res
        if white_pct > 0.35 and (aspect_ratio > 1.2 or coco_class in ['Cup', 'Bottle']):
            res = dict(BRAND_CATALOG['amul_milk'])
            res['confidence'] = round(0.86 + (white_pct * 0.12), 2)
            res['dominant_color'] = 'Pure White'
            return res
        if coco_class in ['Bottle', 'Cup', 'Glass']:
            key = 'bisleri' if aspect_ratio > 2.0 else 'coca_cola'
            res = dict(BRAND_CATALOG[key])
            res['confidence'] = 0.88
            res['dominant_color'] = 'Aqua / Clear' if key == 'bisleri' else 'Red / Dark'
            return res
        if coco_class in ['Sandwich', 'Pizza', 'Donut', 'Cake']:
            res = dict(BRAND_CATALOG['bread'])
            res['confidence'] = 0.90
            res['dominant_color'] = 'Warm Grain'
            return res
        if coco_class in ['Apple', 'Banana', 'Orange']:
            res = dict(BRAND_CATALOG['apple'])
            res['confidence'] = 0.92
            res['dominant_color'] = 'Natural Red'
            return res
        if coco_class == 'Phone':
            res = dict(BRAND_CATALOG['smart_device'])
            res['confidence'] = 0.94
            res['dominant_color'] = 'Slate Dark'
            return res
        if coco_class in ['Bowl', 'Book']:
            res = dict(BRAND_CATALOG['lays'])
            res['confidence'] = 0.84
            res['dominant_color'] = 'Yellow'
            return res
        res = dict(BRAND_CATALOG['coca_cola'])
        res['confidence'] = 0.80
        res['dominant_color'] = 'Multicolor'
        return res
