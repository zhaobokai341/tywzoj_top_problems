#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
import glob
import re
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, send_from_directory
from werkzeug.utils import secure_filename

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULT_DIR = os.path.join(BASE_DIR, 'result')
PROBLEM_SUMMARY_FILE = os.path.join(BASE_DIR, 'problem_summary.json')
PROBLEMS_FILE = os.path.join(BASE_DIR, 'problems.json')
IMAGES_DIR = os.path.join(BASE_DIR, 'images')


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/result/files')
def get_result_files():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    search = request.args.get('search', '', type=str)
    sort_by = request.args.get('sort_by', 'name', type=str)
    sort_order = request.args.get('sort_order', 'asc', type=str)
    
    files = []
    for filepath in glob.glob(os.path.join(RESULT_DIR, '*.html')):
        filename = os.path.basename(filepath)
        stat = os.stat(filepath)
        files.append({
            'name': filename,
            'path': filepath,
            'size': stat.st_size,
            'modified': stat.st_mtime,
            'type': 'html'
        })
    
    if search:
        files = [f for f in files if search.lower() in f['name'].lower()]
    
    if sort_by == 'name':
        files.sort(key=lambda x: extract_number(x['name']), reverse=(sort_order == 'desc'))
    elif sort_by == 'size':
        files.sort(key=lambda x: x['size'], reverse=(sort_order == 'desc'))
    elif sort_by == 'modified':
        files.sort(key=lambda x: x['modified'], reverse=(sort_order == 'desc'))
    
    total = len(files)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_files = files[start:end]
    
    return jsonify({
        'files': paginated_files,
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': (total + per_page - 1) // per_page
    })


def extract_number(filename):
    match = re.search(r'(\d+)', filename)
    return int(match.group(1)) if match else 0


@app.route('/api/result/file/<filename>')
def get_result_file(filename):
    filepath = os.path.join(RESULT_DIR, secure_filename(filename))
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    return jsonify({
        'name': filename,
        'content': content,
        'size': os.path.getsize(filepath)
    })


@app.route('/api/result/file/<filename>', methods=['PUT'])
def update_result_file(filename):
    filepath = os.path.join(RESULT_DIR, secure_filename(filename))
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404
    
    data = request.get_json()
    content = data.get('content', '')
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return jsonify({'message': 'File updated successfully', 'size': os.path.getsize(filepath)})


@app.route('/api/result/file/<filename>', methods=['DELETE'])
def delete_result_file(filename):
    filepath = os.path.join(RESULT_DIR, secure_filename(filename))
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404
    
    os.remove(filepath)
    return jsonify({'message': 'File deleted successfully'})


@app.route('/api/result/file', methods=['POST'])
def create_result_file():
    data = request.get_json()
    filename = secure_filename(data.get('filename', ''))
    content = data.get('content', '')
    
    if not filename:
        return jsonify({'error': 'Filename is required'}), 400
    
    if not filename.endswith('.html'):
        filename += '.html'
    
    filepath = os.path.join(RESULT_DIR, filename)
    
    if os.path.exists(filepath):
        return jsonify({'error': 'File already exists'}), 400
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return jsonify({'message': 'File created successfully', 'filename': filename}), 201


@app.route('/api/result/files/batch', methods=['DELETE'])
def batch_delete_result_files():
    data = request.get_json()
    filenames = data.get('filenames', [])
    
    deleted = []
    errors = []
    
    for filename in filenames:
        filepath = os.path.join(RESULT_DIR, secure_filename(filename))
        if os.path.exists(filepath):
            os.remove(filepath)
            deleted.append(filename)
        else:
            errors.append(filename)
    
    return jsonify({
        'message': f'Deleted {len(deleted)} files',
        'deleted': deleted,
        'errors': errors
    })


@app.route('/api/result/file/<filename>/rename', methods=['PUT'])
def rename_result_file(filename):
    old_filepath = os.path.join(RESULT_DIR, secure_filename(filename))
    if not os.path.exists(old_filepath):
        return jsonify({'error': 'File not found'}), 404
    
    data = request.get_json()
    new_filename = secure_filename(data.get('new_filename', ''))
    
    if not new_filename:
        return jsonify({'error': 'New filename is required'}), 400
    
    if not new_filename.endswith('.html'):
        new_filename += '.html'
    
    new_filepath = os.path.join(RESULT_DIR, new_filename)
    
    if os.path.exists(new_filepath):
        return jsonify({'error': 'Target filename already exists'}), 400
    
    os.rename(old_filepath, new_filepath)
    
    return jsonify({'message': 'File renamed successfully', 'new_filename': new_filename})


@app.route('/api/result/file/<filename>/copy', methods=['POST'])
def copy_result_file(filename):
    source_filepath = os.path.join(RESULT_DIR, secure_filename(filename))
    if not os.path.exists(source_filepath):
        return jsonify({'error': 'File not found'}), 404
    
    data = request.get_json()
    new_filename = secure_filename(data.get('new_filename', ''))
    
    if not new_filename:
        return jsonify({'error': 'New filename is required'}), 400
    
    if not new_filename.endswith('.html'):
        new_filename += '.html'
    
    new_filepath = os.path.join(RESULT_DIR, new_filename)
    
    if os.path.exists(new_filepath):
        return jsonify({'error': 'Target filename already exists'}), 400
    
    with open(source_filepath, 'r', encoding='utf-8') as src:
        content = src.read()
    
    with open(new_filepath, 'w', encoding='utf-8') as dst:
        dst.write(content)
    
    return jsonify({'message': 'File copied successfully', 'new_filename': new_filename})


@app.route('/api/result/file/<filename>/preview')
def preview_result_file(filename):
    filepath = os.path.join(RESULT_DIR, secure_filename(filename))
    if not os.path.exists(filepath):
        return 'File not found', 404
    
    return send_file(filepath)


@app.route('/api/json/problem_summary')
def get_problem_summary():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    search = request.args.get('search', '', type=str)
    sort_by = request.args.get('sort_by', 'id', type=str)
    sort_order = request.args.get('sort_order', 'asc', type=str)
    
    with open(PROBLEM_SUMMARY_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if search:
        data = [item for item in data if search.lower() in str(item).lower()]
    
    if sort_by in ['id', 'pass', 'submit']:
        def safe_sort_key(x):
            val = x.get(sort_by, 0)
            try:
                return float(val)
            except (ValueError, TypeError):
                return 0
        data.sort(key=safe_sort_key, reverse=(sort_order == 'desc'))
    elif sort_by == 'submit_average':
        def safe_sort_submit_rate(x):
            try:
                submit = float(x.get('submit', 0))
                if submit == 0:
                    return 0
                return float(x.get('pass', 0)) / submit * 100
            except (ValueError, TypeError):
                return 0
        data.sort(key=safe_sort_submit_rate, reverse=(sort_order == 'desc'))
    elif sort_by == 'problem_name':
        data.sort(key=lambda x: x.get('problem_name', ''), reverse=(sort_order == 'desc'))
    
    total = len(data)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_data = data[start:end]
    
    return jsonify({
        'data': paginated_data,
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': (total + per_page - 1) // per_page
    })


@app.route('/api/json/problem_summary', methods=['PUT'])
def update_problem_summary():
    data = request.get_json()
    items = data.get('data', [])
    
    with open(PROBLEM_SUMMARY_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': 'Problem summary updated successfully', 'count': len(items)})


@app.route('/api/json/problem_summary/item/<int:item_id>', methods=['GET'])
def get_problem_summary_item(item_id):
    with open(PROBLEM_SUMMARY_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    item = next((i for i in data if i.get('id') == item_id), None)
    if not item:
        return jsonify({'error': 'Item not found'}), 404
    
    return jsonify(item)


@app.route('/api/json/problem_summary/item', methods=['POST'])
def create_problem_summary_item():
    data = request.get_json()
    
    with open(PROBLEM_SUMMARY_FILE, 'r', encoding='utf-8') as f:
        items = json.load(f)
    
    max_id = max((i.get('id', 0) for i in items), default=0)
    data['id'] = max_id + 1
    
    items.append(data)
    
    with open(PROBLEM_SUMMARY_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': 'Item created successfully', 'id': data['id']}), 201


@app.route('/api/json/problem_summary/item/<int:item_id>', methods=['PUT'])
def update_problem_summary_item(item_id):
    data = request.get_json()
    
    with open(PROBLEM_SUMMARY_FILE, 'r', encoding='utf-8') as f:
        items = json.load(f)
    
    item = next((i for i in items if i.get('id') == item_id), None)
    if not item:
        return jsonify({'error': 'Item not found'}), 404
    
    item.update(data)
    
    with open(PROBLEM_SUMMARY_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': 'Item updated successfully'})


@app.route('/api/json/problem_summary/item/<int:item_id>', methods=['DELETE'])
def delete_problem_summary_item(item_id):
    with open(PROBLEM_SUMMARY_FILE, 'r', encoding='utf-8') as f:
        items = json.load(f)
    
    items = [i for i in items if i.get('id') != item_id]
    
    with open(PROBLEM_SUMMARY_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': 'Item deleted successfully'})


@app.route('/api/json/problem_summary/items/batch', methods=['DELETE'])
def batch_delete_problem_summary_items():
    data = request.get_json()
    item_ids = data.get('ids', [])
    
    with open(PROBLEM_SUMMARY_FILE, 'r', encoding='utf-8') as f:
        items = json.load(f)
    
    items = [i for i in items if i.get('id') not in item_ids]
    
    with open(PROBLEM_SUMMARY_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': f'Deleted {len(item_ids)} items'})


@app.route('/api/json/problems')
def get_problems():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    search = request.args.get('search', '', type=str)
    sort_by = request.args.get('sort_by', 'id', type=str)
    sort_order = request.args.get('sort_order', 'asc', type=str)
    tag_filter = request.args.get('tag', '', type=str)
    
    with open(PROBLEMS_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if search:
        data = [item for item in data if search.lower() in str(item).lower()]
    
    if tag_filter:
        data = [item for item in data if tag_filter in item.get('tags', [])]
    
    if sort_by in ['id', 'pass', 'submit']:
        def safe_sort_key_problems(x):
            val = x.get(sort_by, 0)
            try:
                return float(val)
            except (ValueError, TypeError):
                return 0
        data.sort(key=safe_sort_key_problems, reverse=(sort_order == 'desc'))
    elif sort_by == 'submit_average':
        def safe_sort_submit_rate_problems(x):
            try:
                submit = float(x.get('submit', 0))
                if submit == 0:
                    return 0
                return float(x.get('pass', 0)) / submit * 100
            except (ValueError, TypeError):
                return 0
        data.sort(key=safe_sort_submit_rate_problems, reverse=(sort_order == 'desc'))
    elif sort_by == 'problem_name':
        data.sort(key=lambda x: x.get('problem_name', ''), reverse=(sort_order == 'desc'))
    
    total = len(data)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_data = data[start:end]
    
    all_tags = set()
    for item in data:
        all_tags.update(item.get('tags', []))
    
    return jsonify({
        'data': paginated_data,
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': (total + per_page - 1) // per_page,
        'tags': sorted(list(all_tags))
    })


@app.route('/api/json/problems', methods=['PUT'])
def update_problems():
    data = request.get_json()
    items = data.get('data', [])
    
    with open(PROBLEMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': 'Problems updated successfully', 'count': len(items)})


@app.route('/api/json/problems/item/<int:item_id>', methods=['GET'])
def get_problem_item(item_id):
    with open(PROBLEMS_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    item = next((i for i in data if i.get('id') == item_id), None)
    if not item:
        return jsonify({'error': 'Item not found'}), 404
    
    return jsonify(item)


@app.route('/api/json/problems/item', methods=['POST'])
def create_problem_item():
    data = request.get_json()
    
    with open(PROBLEMS_FILE, 'r', encoding='utf-8') as f:
        items = json.load(f)
    
    max_id = max((i.get('id', 0) for i in items), default=0)
    data['id'] = max_id + 1
    
    items.append(data)
    
    with open(PROBLEMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': 'Item created successfully', 'id': data['id']}), 201


@app.route('/api/json/problems/item/<int:item_id>', methods=['PUT'])
def update_problem_item(item_id):
    data = request.get_json()
    
    with open(PROBLEMS_FILE, 'r', encoding='utf-8') as f:
        items = json.load(f)
    
    item = next((i for i in items if i.get('id') == item_id), None)
    if not item:
        return jsonify({'error': 'Item not found'}), 404
    
    item.update(data)
    
    with open(PROBLEMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': 'Item updated successfully'})


@app.route('/api/json/problems/item/<int:item_id>', methods=['DELETE'])
def delete_problem_item(item_id):
    with open(PROBLEMS_FILE, 'r', encoding='utf-8') as f:
        items = json.load(f)
    
    items = [i for i in items if i.get('id') != item_id]
    
    with open(PROBLEMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': 'Item deleted successfully'})


@app.route('/api/json/problems/items/batch', methods=['DELETE'])
def batch_delete_problem_items():
    data = request.get_json()
    item_ids = data.get('ids', [])
    
    with open(PROBLEMS_FILE, 'r', encoding='utf-8') as f:
        items = json.load(f)
    
    items = [i for i in items if i.get('id') not in item_ids]
    
    with open(PROBLEMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    return jsonify({'message': f'Deleted {len(item_ids)} items'})


@app.route('/images/<filename>')
def get_image(filename):
    if not os.path.exists(IMAGES_DIR):
        return jsonify({'error': 'Images directory not found'}), 404
    
    filepath = os.path.join(IMAGES_DIR, secure_filename(filename))
    if not os.path.exists(filepath):
        return jsonify({'error': 'Image not found'}), 404
    
    return send_file(filepath)


@app.route('/api/stats')
def get_stats():
    result_files = len(glob.glob(os.path.join(RESULT_DIR, '*.html')))
    
    with open(PROBLEM_SUMMARY_FILE, 'r', encoding='utf-8') as f:
        problem_summary_count = len(json.load(f))
    
    with open(PROBLEMS_FILE, 'r', encoding='utf-8') as f:
        problems_count = len(json.load(f))
    
    return jsonify({
        'result_files': result_files,
        'problem_summary_count': problem_summary_count,
        'problems_count': problems_count
    })


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)