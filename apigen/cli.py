"""APIGen CLI 入口。"""
import click

from apigen import __version__


@click.group()
@click.version_option(version=__version__)
def main():
    """APIGen — API 智能测试生成引擎。"""


@main.command()
@click.argument("source")
@click.option("--output", "-o", default="parse_report.json", help="输出文件路径")
@click.option("--strict", is_flag=True, help="严格模式：遇到非标准字段报错而非跳过")
def parse(source, output, strict):
    """解析 OpenAPI/Swagger 文档，输出接口清单报告。

    SOURCE 支持：本地文件路径 / http(s) URL / GitHub raw URL。
    """
    from apigen.parser.spec_loader import SpecLoader
    from apigen.parser.schema_parser import SchemaParser

    loader = SpecLoader()
    spec = loader.load(source)
    parser = SchemaParser(strict=strict)
    result = parser.parse(spec)
    result.write_json(output)
    click.echo(f"解析完成: {len(result.operations)} 个接口操作 -> {output}")


@main.command()
@click.argument("source")
@click.option("--output", "-o", default="cases.yaml", help="输出文件路径")
@click.option("--strategy", "-s", multiple=True,
              type=click.Choice(["equivalence", "boundary", "pairwise", "exception"]),
              help="指定生成策略，默认全部")
def generate(source, output, strategy):
    """从 OpenAPI/Swagger 文档生成测试用例（YAML DSL）。"""
    from apigen.parser.spec_loader import SpecLoader
    from apigen.parser.schema_parser import SchemaParser
    from apigen.generator import generate_all
    from apigen.generator.dsl_writer import write_cases_yaml

    loader = SpecLoader()
    spec = loader.load(source)
    parser = SchemaParser(strict=False)
    parsed = parser.parse(spec)

    strategy_list = list(strategy) or ["equivalence", "boundary", "pairwise", "exception"]
    cases = generate_all(parsed.operations, strategy_list)
    # base_url 从 spec 的 servers 自动取（Swagger 2.0 由 parse 从 host/basePath 转换），
    # 生成的 YAML 开箱即用，不用手动改
    base_url = parsed.servers[0] if parsed.servers else ""
    write_cases_yaml(cases, output, base_url=base_url)
    click.echo(f"生成完成: {len(cases)} 个用例 -> {output}")


@main.command()
@click.argument("spec", type=click.Path(exists=True))
@click.option("--report", "-r", default="reports/junit.xml", help="报告输出路径")
def run(spec, report):
    """执行 YAML DSL 测试用例。

    ⚠️ 用 load_dsl 而不是 load_cases：DSL 文件里的 config（base_url / auth /
    timeout / retry）必须传给 TestRunner，否则请求全打到空 URL 上。
    """
    from apigen.executor.dsl_loader import load_dsl
    from apigen.executor.test_runner import TestRunner
    from apigen.reporter.console_reporter import ConsoleReporter

    doc = load_dsl(spec)
    runner = TestRunner(config=doc.config)  # ← base_url/auth 等从 DSL 的 config 读
    results = runner.run_all(doc.cases)
    ConsoleReporter.print_summary(results)
    ConsoleReporter.write_junit_xml(results, report)
    if results.failed:
        raise SystemExit(1)  # 有失败用例时返回非零退出码，方便 CI 判断


@main.command()
@click.argument("old_spec")
@click.argument("new_spec")
@click.option("--cases", "-c", type=click.Path(exists=True),
              help="已有用例 YAML，用于关联受影响用例")
@click.option("--output", "-o", default="reports/diff_report.json", help="报告输出路径")
def diff(old_spec, new_spec, cases, output):
    """对比两个 OpenAPI/Swagger 文档，输出字段级变更报告。"""
    from apigen.parser.spec_loader import SpecLoader
    from apigen.parser.diff_analyzer import DiffAnalyzer
    from apigen.reporter.console_reporter import print_diff_report

    loader = SpecLoader()
    old = loader.load(old_spec)
    new = loader.load(new_spec)

    existing_cases = None
    if cases:
        from apigen.executor.dsl_loader import load_cases
        existing_cases = load_cases(cases)

    analyzer = DiffAnalyzer()
    report = analyzer.compare(old, new, existing_cases)
    report.write_json(output)
    print_diff_report(report)


if __name__ == "__main__":
    # 支持 `python -m apigen.cli run ...` 这种调用方式
    # （8.5/8.6 的验证步骤用的是这种写法；装好包后直接 `apigen ...` 也行）
    main()