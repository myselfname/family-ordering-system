"""家庭点餐系统 API - Vercel Serverless Function"""

import json
import os
import time

from flask import Flask, request, jsonify

app = Flask(__name__)

# ── 数据存储（/tmp 在同一实例内持久化）──
DATA_FILE = '/tmp/family_orders.json'


def _load():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []


def _save(orders):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(orders, f, ensure_ascii=False)


# ── API 路由 ──

@app.route('/api/orders', methods=['GET'])
def get_orders():
    return jsonify(_load())


@app.route('/api/orders', methods=['POST'])
def create_order():
    data = request.get_json(silent=True)
    if not data or not all(k in data for k in ('date', 'meal', 'person', 'dishes')):
        return jsonify({'error': '缺少必填字段'}), 400

    order = {
        'id': int(time.time() * 1000),
        'date': data['date'],
        'meal': data['meal'],
        'person': data['person'],
        'dishes': data['dishes'],
        'createdAt': time.strftime('%Y-%m-%d %H:%M:%S'),
    }

    orders = _load()
    orders.insert(0, order)
    if len(orders) > 200:
        orders = orders[:200]
    _save(orders)

    return jsonify(order), 201


@app.route('/api/orders/<int:oid>', methods=['DELETE'])
def delete_order(oid):
    orders = [o for o in _load() if o.get('id') != oid]
    _save(orders)
    return jsonify({'ok': True})
