"""家庭点餐系统 - 绿意食光"""

import json
import os
import time

from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__, static_folder='public')

# ── 数据存储 ──
ORDERS_KEY = 'family_orders'


def _get_redis():
    """获取 Upstash Redis 连接"""
    try:
        from upstash_redis import Redis
        url = os.environ.get('KV_REST_API_URL') or os.environ.get('UPSTASH_REDIS_REST_URL')
        token = os.environ.get('KV_REST_API_TOKEN') or os.environ.get('UPSTASH_REDIS_REST_TOKEN')
        if url and token:
            return Redis(url=url, token=token)
    except Exception:
        pass
    return None


_redis = _get_redis()


def _load():
    """加载订单列表"""
    if _redis:
        try:
            data = _redis.get(ORDERS_KEY)
            if data is None:
                return []
            if isinstance(data, str):
                return json.loads(data)
            if isinstance(data, list):
                return data
            return []
        except Exception:
            return []
    try:
        with open('/tmp/family_orders.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []


def _save(orders):
    """保存订单列表"""
    if _redis:
        _redis.set(ORDERS_KEY, json.dumps(orders, ensure_ascii=False))
        return
    with open('/tmp/family_orders.json', 'w', encoding='utf-8') as f:
        json.dump(orders, f, ensure_ascii=False)


# ── 页面 ──

@app.route('/')
def index():
    return send_from_directory('public', 'index.html')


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


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
