# annopi 示例文件

本目录包含 annopi 的示例配置和模板文件。

## 文件列表

### cellranger_report_template.rst.j2

Cell Ranger 模块的 Jinja2 报告模板示例。

**功能展示：**

- 使用 `data` 变量引用扫描的文件
- 使用 Jinja2 循环和条件渲染
- 表格、图片、代码块等常见元素
- 变量过滤器（`default`, `length` 等）

**使用方法：**

1. 复制到模块目录：
   ```bash
   cp examples/cellranger_report_template.rst.j2 ~/.annopi/tasks/cellranger/v1.0.0/report.rst.j2
   ```

2. 在 pipeline.yml 中定义报告任务：
   ```yaml
   tasks:
     cellranger:
       command: cellranger count --id=${sample.id} ...

     cellranger_report:
       command: |
         annopi report \
           ~/.annopi/tasks/cellranger/v1.0.0/report.rst.j2 \
           report/source/cellranger.rst \
           --data upload/cellranger
       depends: [cellranger]
   ```

3. 执行流程：
   ```bash
   annopi conf -p pipeline.yml -c project.yml
   annopi run
   ```

**参考文档：**

- [报告系统设计](../docs/REPORT_SYSTEM.md)
- [模块开发指南](../docs/MODULE_DEVELOPMENT.md)

## 更多示例

更多示例正在开发中，敬请期待。
