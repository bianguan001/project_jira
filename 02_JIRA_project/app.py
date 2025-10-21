"""
Flask主程序
提供Web界面和API接口
"""
from flask import Flask, render_template, request, jsonify, redirect, url_for
from models import Database, Project, SubProject, ProfessionalLine
from jira_service import JiraService
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0  # 禁用静态文件缓存

# 初始化数据库和服务
db = Database()
project_model = Project(db)
sub_project_model = SubProject(db)
professional_line_model = ProfessionalLine(db)
jira_service = JiraService()


@app.route('/')
def index():
    """首页 - 显示所有大项目"""
    projects = project_model.get_all()
    return render_template('index.html', projects=projects)


@app.route('/test_api')
def test_api():
    """测试API页面"""
    with open('test_api.html', 'r', encoding='utf-8') as f:
        return f.read()


@app.route('/project/create', methods=['POST'])
def create_project():
    """创建大项目并自动生成专业线子项目"""
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    jql_project = request.form.get('jql_project', '').strip()
    jql_model = request.form.get('jql_model', '').strip()
    
    if not name:
        return jsonify({"status": 400, "msg": "项目名称不能为空"})
    
    try:
        # 创建大项目(包含项目和机型配置)
        project_id = project_model.create(name, description, jql_project, jql_model)
        
        # 获取所有专业线
        professional_lines = professional_line_model.get_all()
        
        # 默认JQL配置
        default_issuetype = "测试子缺陷,子缺陷,用户反馈,缺陷,新品导入子缺陷,用户反馈"
        default_status = "新建,处理中,测试中,已验证-待合入,已关闭--待合入,已合入,挂起审核,挂起申请"
        
        # 为每个专业线创建子项目
        created_count = 0
        for line in professional_lines:
            sub_project_name = f"{name}-{line['name']}"
            jql_config = {
                'jql_project': jql_project,  # 自动填充大项目的项目配置
                'jql_model': jql_model,      # 自动填充大项目的机型配置
                'jql_issuetype': default_issuetype,
                'jql_assignee': line['jql_value'],  # 自动填充专业线配置
                'jql_status': default_status
            }
            
            try:
                sub_id = sub_project_model.create(project_id, sub_project_name, jql_config)
                # 更新关联的专业线 ID
                conn = db.get_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE sub_projects SET professional_line_id = ? WHERE id = ?",
                    (line['id'], sub_id)
                )
                conn.commit()
                conn.close()
                created_count += 1
            except Exception as e:
                print(f"创建子项目失败: {sub_project_name}, 错误: {e}")
        
        return jsonify({
            "status": 0,
            "msg": f"创建成功，自动生成{created_count}个专业线子项目",
            "project_id": project_id
        })
    except Exception as e:
        return jsonify({"status": 400, "msg": f"创建失败: {str(e)}"})


@app.route('/project/<int:project_id>/delete', methods=['POST'])
def delete_project(project_id):
    """删除大项目"""
    success = project_model.delete(project_id)
    if success:
        return jsonify({"status": 0, "msg": "删除成功"})
    else:
        return jsonify({"status": 400, "msg": "删除失败"})


@app.route('/project/<int:project_id>')
def view_project(project_id):
    """查看项目详情 - 显示子项目列表"""
    project = project_model.get_by_id(project_id)
    if not project:
        return "项目不存在", 404
    
    projects = project_model.get_all()
    sub_projects = sub_project_model.get_by_project(project_id)
    
    # 获取专业线信息(用于子项目列表显示)
    professional_lines = {line['id']: line for line in professional_line_model.get_all()}
    
    return render_template('project_detail.html', 
                         project=project, 
                         projects=projects, 
                         sub_projects=sub_projects,
                         professional_lines=professional_lines)


@app.route('/project/<int:project_id>/sub_project/create', methods=['POST'])
def create_sub_project(project_id):
    """创建子项目"""
    name = request.form.get('name', '').strip()
    
    if not name:
        return jsonify({"status": 400, "msg": "子项目名称不能为空"})
    
    jql_config = {
        'jql_project': request.form.get('jql_project', '').strip(),
        'jql_model': request.form.get('jql_model', '').strip(),
        'jql_issuetype': request.form.get('jql_issuetype', '').strip(),
        'jql_assignee': request.form.get('jql_assignee', '').strip(),
        'jql_status': request.form.get('jql_status', '').strip()
    }
    
    try:
        sub_project_id = sub_project_model.create(project_id, name, jql_config)
        return jsonify({"status": 0, "msg": "创建成功", "sub_project_id": sub_project_id})
    except Exception as e:
        return jsonify({"status": 400, "msg": f"创建失败: {str(e)}"})


@app.route('/sub_project/<int:sub_project_id>/delete', methods=['POST'])
def delete_sub_project(sub_project_id):
    """删除子项目"""
    success = sub_project_model.delete(sub_project_id)
    if success:
        return jsonify({"status": 0, "msg": "删除成功"})
    else:
        return jsonify({"status": 400, "msg": "删除失败"})


@app.route('/sub_project/<int:sub_project_id>/update', methods=['POST'])
def update_sub_project(sub_project_id):
    """更新子项目"""
    name = request.form.get('name', '').strip()
    
    if not name:
        return jsonify({"status": 400, "msg": "子项目名称不能为空"})
    
    jql_config = {
        'jql_project': request.form.get('jql_project', '').strip(),
        'jql_model': request.form.get('jql_model', '').strip(),
        'jql_issuetype': request.form.get('jql_issuetype', '').strip(),
        'jql_assignee': request.form.get('jql_assignee', '').strip(),
        'jql_status': request.form.get('jql_status', '').strip()
    }
    
    try:
        success = sub_project_model.update(sub_project_id, name, jql_config)
        if success:
            return jsonify({"status": 0, "msg": "更新成功"})
        else:
            return jsonify({"status": 400, "msg": "更新失败"})
    except Exception as e:
        return jsonify({"status": 400, "msg": f"更新失败: {str(e)}"})


@app.route('/sub_project/<int:sub_project_id>/data')
def view_sub_project_data(sub_project_id):
    """查看子项目数据"""
    sub_project = sub_project_model.get_by_id(sub_project_id)
    if not sub_project:
        return "子项目不存在", 404
    
    project = project_model.get_by_id(sub_project['project_id'])
    
    return render_template('data_view.html', 
                         project=project, 
                         sub_project=sub_project)


@app.route('/api/sub_project/<int:sub_project_id>/count')
def get_issue_count(sub_project_id):
    """快速获取问题总数API"""
    # 构建JQL
    jql = sub_project_model.build_jql(sub_project_id)
    
    print(f"\n{'='*60}")
    print(f"[获取总数] 子项目ID: {sub_project_id}")
    print(f"[获取总数] 生成的JQL: {jql}")
    print(f"{'='*60}\n")
    
    if not jql:
        return jsonify({
            "status": 400,
            "msg": "JQL构建失败,请检查配置"
        })
    
    # 快速获取总数
    result = jira_service.get_issue_count(jql)
    
    print(f"[获取总数] 结果 - 状态: {result['status']}, 总数: {result.get('total', 0)}")
    
    if result["status"] != 0:
        print(f"[获取总数] 错误详情: {result}")
        return jsonify(result)
    
    return jsonify({
        "status": 0,
        "msg": "success",
        "jql": jql,
        "total": result["total"]
    })


@app.route('/api/sub_project/<int:sub_project_id>/fetch_data')
def fetch_jira_data(sub_project_id):
    """获取Jira数据API - 添加防呆验证"""
    # 获取子项目配置
    sub_project = sub_project_model.get_by_id(sub_project_id)
    if not sub_project:
        return jsonify({
            "status": 400,
            "msg": "子项目不存在"
        })
    
    # 防呆验证: 项目和机型不能同时为空
    jql_project = sub_project.get('jql_project', '').strip()
    jql_model = sub_project.get('jql_model', '').strip()
    jql_assignee = sub_project.get('jql_assignee', '').strip()
    
    if not jql_project and not jql_model:
        return jsonify({
            "status": 400,
            "msg": "配置错误：项目和机型不能同时为空，请至少配置其中一项"
        })
    
    # 防呆验证: 经办人不能为空
    if not jql_assignee:
        return jsonify({
            "status": 400,
            "msg": "配置错误：经办人 & 开发工程师字段不能为空，请配置后再获取数据"
        })
    
    # 构建JQL
    jql = sub_project_model.build_jql(sub_project_id)
    
    # 打印调试信息
    print(f"\n{'='*60}")
    print(f"子项目ID: {sub_project_id}")
    print(f"生成的JQL: {jql}")
    print(f"{'='*60}\n")
    
    if not jql:
        return jsonify({
            "status": 400,
            "msg": "JQL构建失败,请检查配置"
        })
    
    # 获取数据
    result = jira_service.get_issues_by_jql(jql)
    
    print(f"获取结果 - 状态: {result['status']}, 消息: {result.get('msg', 'success')}")
    
    if result["status"] != 0:
        print(f"错误详情: {result}")
        return jsonify(result)
    
    issues = result["data"]
    print(f"成功获取 {len(issues)} 条数据")
    
    # 生成交叉表
    cross_table = jira_service.generate_cross_table(issues)
    
    # 获取统计信息
    statistics = jira_service.get_statistics(issues)
    
    return jsonify({
        "status": 0,
        "msg": "success",
        "jql": jql,
        "issues": issues,
        "cross_table": cross_table,
        "statistics": statistics,
        "total": len(issues)
    })


# ==================== 专业线管理API ====================

@app.route('/settings/professional_lines')
def professional_lines_page():
    """专业线管理页面"""
    lines = professional_line_model.get_all()
    return render_template('professional_lines.html', lines=lines)


@app.route('/api/professional_lines')
def get_professional_lines():
    """获取所有专业线"""
    lines = professional_line_model.get_all()
    return jsonify({"status": 0, "data": lines})


@app.route('/api/professional_lines/create', methods=['POST'])
def create_professional_line():
    """创建专业线"""
    name = request.form.get('name', '').strip()
    jql_value = request.form.get('jql_value', '').strip()
    
    if not name:
        return jsonify({"status": 400, "msg": "专业线名称不能为空"})
    
    try:
        line_id = professional_line_model.create(name, jql_value)
        return jsonify({"status": 0, "msg": "创建成功", "line_id": line_id})
    except Exception as e:
        return jsonify({"status": 400, "msg": f"创建失败: {str(e)}"})


@app.route('/api/professional_lines/<int:line_id>/update', methods=['POST'])
def update_professional_line(line_id):
    """更新专业线"""
    name = request.form.get('name', '').strip()
    jql_value = request.form.get('jql_value', '').strip()
    
    if not name:
        return jsonify({"status": 400, "msg": "专业线名称不能为空"})
    
    try:
        success = professional_line_model.update(line_id, name, jql_value)
        if success:
            return jsonify({"status": 0, "msg": "更新成功"})
        else:
            return jsonify({"status": 400, "msg": "更新失败"})
    except Exception as e:
        return jsonify({"status": 400, "msg": f"更新失败: {str(e)}"})


@app.route('/api/professional_lines/<int:line_id>/delete', methods=['POST'])
def delete_professional_line(line_id):
    """删除专业线"""
    try:
        success = professional_line_model.delete(line_id)
        if success:
            return jsonify({"status": 0, "msg": "删除成功"})
        else:
            return jsonify({"status": 400, "msg": "删除失败"})
    except Exception as e:
        return jsonify({"status": 400, "msg": f"删除失败: {str(e)}"})


if __name__ == '__main__':
    # 确保模板目录存在
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    # 添加响应头禁用缓存
    @app.after_request
    def add_header(response):
        # 对静态文件禁用缓存
        if 'Cache-Control' not in response.headers:
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
        return response
    
    app.run(debug=True, host='0.0.0.0', port=5000)
