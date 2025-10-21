"""
Jira数据服务层
封装Jira数据获取和处理逻辑
"""
from typing import List, Dict, Any
from cvte_jira_demo import CvteJira
from collections import defaultdict


class JiraService:
    """Jira数据服务类"""
    
    def __init__(self):
        self.jira_client = CvteJira()
    
    def get_issue_count(self, jql: str) -> Dict[str, Any]:
        """快速获取问题总数，不获取详细数据
        
        Args:
            jql: JQL查询语句
            
        Returns:
            包含状态码、消息和总数的字典
        """
        # 只获取key字段，最多1条，用于快速获取总数
        result = self.jira_client.get_jira_data(jql, "key")
        
        if result.get("status") != 0 or "data" not in result:
            return {
                "status": result.get("status", 400),
                "msg": result.get("msg", "获取数据失败"),
                "total": 0
            }
        
        total = result["data"].get("total", 0)
        
        return {
            "status": 0,
            "msg": "success",
            "total": total
        }
    
    def get_issues_by_jql(self, jql: str) -> Dict[str, Any]:
        """根据JQL获取问题列表
        
        Args:
            jql: JQL查询语句
            
        Returns:
            包含状态码、消息和数据的字典
        """
        # 定义需要获取的字段，添加comment(备注字段)和customfield_10505(开发工程师)
        fields = "key,summary,assignee,created,issuetype,status,reporter,duedate,customfield_10505,comment"
        
        print(f"[JiraService] 开始获取数据, JQL: {jql}")
        
        result = self.jira_client.get_jira_data(jql, fields)
        
        if result.get("status") != 0 or "data" not in result:
            print(f"[JiraService] 获取失败: {result.get('msg')}")
            return {
                "status": result.get("status", 400),
                "msg": result.get("msg", "获取数据失败"),
                "data": []
            }
        
        # 解析并格式化数据
        issues_data = result["data"].get("issues", [])
        print(f"[JiraService] 获取到 {len(issues_data)} 条原始数据")
        
        formatted_issues = self._format_issues(issues_data)
        print(f"[JiraService] 格式化完成, {len(formatted_issues)} 条数据")
        
        return {
            "status": 0,
            "msg": "success",
            "data": formatted_issues,
            "total": len(formatted_issues)
        }
    
    def _format_issues(self, issues: List[Dict]) -> List[Dict]:
        """格式化问题数据
        
        将Jira API返回的原始数据格式化为前端需要的格式
        """
        from datetime import datetime
        
        formatted = []
        current_date = datetime.now().date()
        
        for issue in issues:
            fields = issue.get("fields", {})
            
            # 提取经办人
            assignee = fields.get("assignee")
            assignee_name = assignee.get("displayName", "未分配") if assignee else "未分配"
            
            # 提取开发工程师(customfield_10505)
            developer = fields.get("customfield_10505")
            if developer:
                if isinstance(developer, dict):
                    developer_name = developer.get("displayName", "")
                elif isinstance(developer, list) and len(developer) > 0:
                    developer_name = developer[0].get("displayName", "") if isinstance(developer[0], dict) else str(developer[0])
                else:
                    developer_name = str(developer) if developer else ""
            else:
                developer_name = ""
            
            # 提取报告人
            reporter = fields.get("reporter")
            reporter_name = reporter.get("displayName", "") if reporter else ""
            
            # 提取类型
            issuetype = fields.get("issuetype")
            issuetype_name = issuetype.get("name", "") if issuetype else ""
            
            # 提取状态
            status = fields.get("status")
            status_name = status.get("name", "") if status else ""
            
            # 处理备注字段(comment) - 计算7天更新
            has_recent_update = "无"
            comments_data = fields.get("comment")
            
            if comments_data and isinstance(comments_data, dict):
                comment_list = comments_data.get("comments", [])
                if comment_list and isinstance(comment_list, list) and len(comment_list) > 0:
                    # 获取最后一条备注
                    last_comment = comment_list[-1]
                    created_str = last_comment.get("created", "")
                    
                    if created_str:
                        try:
                            # 解析日期 (Jira返回格式: "2024-01-15T10:30:45.000+0800")
                            comment_date = datetime.fromisoformat(created_str.replace("+0800", "")).date()
                            # 计算天数差
                            days_diff = (current_date - comment_date).days
                            
                            if days_diff <= 7:
                                has_recent_update = "有"
                        except Exception as e:
                            print(f"[警告] 解析备注日期失败: {created_str}, 错误: {e}")
            
            formatted.append({
                "jira_id": issue.get("key", ""),
                "summary": fields.get("summary", ""),
                "assignee": assignee_name,
                "developer": developer_name,
                "created": fields.get("created", "")[:10] if fields.get("created") else "",  # 只取日期部分
                "issuetype": issuetype_name,
                "status": status_name,
                "reporter": reporter_name,
                "duedate": fields.get("duedate", "") or "",
                "has_recent_update": has_recent_update  # 新增字段
            })
        
        return formatted
    
    def generate_cross_table(self, issues: List[Dict]) -> Dict[str, Any]:
        """生成经办人×状态的交叉统计表
        
        Args:
            issues: 格式化后的问题列表
            
        Returns:
            包含表头、行数据和合计的字典
        """
        # 统计数据
        stats = defaultdict(lambda: defaultdict(int))
        status_set = set()
        assignee_set = set()
        
        for issue in issues:
            assignee = issue.get("assignee", "未分配")
            status = issue.get("status", "未知")
            
            stats[assignee][status] += 1
            status_set.add(status)
            assignee_set.add(assignee)
        
        # 排序
        statuses = sorted(status_set)
        assignees = sorted(assignee_set)
        
        # 构建表格数据
        table_data = []
        status_totals = defaultdict(int)
        
        for assignee in assignees:
            row = {
                "assignee": assignee,
                "statuses": {},
                "total": 0
            }
            
            for status in statuses:
                count = stats[assignee][status]
                row["statuses"][status] = count
                row["total"] += count
                status_totals[status] += count
            
            table_data.append(row)
        
        # 计算总计
        grand_total = sum(status_totals.values())
        
        return {
            "statuses": statuses,
            "assignees": assignees,
            "data": table_data,
            "status_totals": dict(status_totals),
            "grand_total": grand_total
        }
    
    def get_statistics(self, issues: List[Dict]) -> Dict[str, Any]:
        """获取数据统计信息
        
        Args:
            issues: 格式化后的问题列表
            
        Returns:
            统计信息字典
        """
        if not issues:
            return {
                "total": 0,
                "by_status": {},
                "by_assignee": {},
                "by_type": {}
            }
        
        by_status = defaultdict(int)
        by_assignee = defaultdict(int)
        by_type = defaultdict(int)
        
        for issue in issues:
            by_status[issue.get("status", "未知")] += 1
            by_assignee[issue.get("assignee", "未分配")] += 1
            by_type[issue.get("issuetype", "未知")] += 1
        
        return {
            "total": len(issues),
            "by_status": dict(by_status),
            "by_assignee": dict(by_assignee),
            "by_type": dict(by_type)
        }
