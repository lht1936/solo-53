from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.scanners.manager import get_startup_manager
from backend.models.startup_item import StartupItemType
from backend.utils.process_monitor import get_process_monitor

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'frontend', 'templates'),
    static_folder=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'frontend', 'static')
)
CORS(app)

manager = get_startup_manager()
process_monitor = get_process_monitor()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/items', methods=['GET'])
def get_items():
    refresh = request.args.get('refresh', 'false').lower() == 'true'
    item_type = request.args.get('type', None)
    
    if item_type:
        try:
            type_enum = StartupItemType[item_type.upper()]
            items = manager.get_by_type(type_enum)
        except KeyError:
            return jsonify({"error": "Invalid type"}), 400
    else:
        items = manager.scan_all(refresh=refresh)
    
    return jsonify([item.to_dict() for item in items])


@app.route('/api/items/<item_id>', methods=['GET'])
def get_item(item_id):
    item = manager.get_by_id(item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404
    
    item = manager.refresh_process_info(item)
    return jsonify(item.to_dict())


@app.route('/api/items/<item_id>/disable', methods=['POST'])
def disable_item(item_id):
    success, message = manager.disable_item(item_id)
    if not success:
        return jsonify({"success": False, "message": message}), 400
    return jsonify({"success": True, "message": message})


@app.route('/api/items/<item_id>/enable', methods=['POST'])
def enable_item(item_id):
    success, message = manager.enable_item(item_id)
    if not success:
        return jsonify({"success": False, "message": message}), 400
    return jsonify({"success": True, "message": message})


@app.route('/api/items/<item_id>/refresh', methods=['POST'])
def refresh_item(item_id):
    item = manager.get_by_id(item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404
    
    item = manager.refresh_process_info(item)
    return jsonify(item.to_dict())


@app.route('/api/stats', methods=['GET'])
def get_stats():
    stats = manager.get_statistics()
    return jsonify(stats)


@app.route('/api/processes', methods=['GET'])
def get_processes():
    processes = process_monitor.get_all_processes()
    return jsonify(processes)


@app.route('/api/types', methods=['GET'])
def get_types():
    types = [
        {"value": t.value, "name": t.value} for t in StartupItemType
    ]
    return jsonify(types)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
