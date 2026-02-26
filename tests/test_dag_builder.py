import pytest
from annomonitor.executor.dag_builder import DAGBuilder


def test_build_dag_simple():
    dependencies = {"qc": ["cellranger"]}
    tasks = ["cellranger", "qc"]
    dag = DAGBuilder(tasks, dependencies)
    assert dag.get_level("cellranger") == 1
    assert dag.get_level("qc") == 2


def test_build_dag_parallel():
    dependencies = {"merge": ["qc", "statistics"]}
    tasks = ["cellranger", "qc", "statistics", "merge"]
    dag = DAGBuilder(tasks, dependencies)
    assert dag.get_level("cellranger") == 1
    assert dag.get_level("qc") == 1
    assert dag.get_level("statistics") == 1
    assert dag.get_level("merge") == 2


def test_build_dag_chain():
    dependencies = {"qc": ["cellranger"], "merge": ["qc"]}
    tasks = ["cellranger", "qc", "merge"]
    dag = DAGBuilder(tasks, dependencies)
    assert dag.get_level("cellranger") == 1
    assert dag.get_level("qc") == 2
    assert dag.get_level("merge") == 3


def test_build_dag_complex():
    dependencies = {
        "qc": ["cellranger"],
        "statistics": ["cellranger"],
        "merge": ["qc", "statistics"],
    }
    tasks = ["cellranger", "qc", "statistics", "merge"]
    dag = DAGBuilder(tasks, dependencies)
    assert dag.get_level("cellranger") == 1
    assert dag.get_level("qc") == 2
    assert dag.get_level("statistics") == 2
    assert dag.get_level("merge") == 3


def test_numbered_names():
    dependencies = {
        "qc": ["cellranger"],
        "statistics": ["cellranger"],
        "merge": ["qc", "statistics"],
    }
    tasks = ["cellranger", "qc", "statistics", "merge"]
    dag = DAGBuilder(tasks, dependencies)
    names = dag.get_numbered_names()
    assert names["cellranger"] == "1-0-cellranger"
    assert names["qc"] == "2-0-qc"
    assert names["statistics"] == "2-1-statistics"
    assert names["merge"] == "3-0-merge"


def test_topological_order():
    dependencies = {"qc": ["cellranger"], "merge": ["qc"]}
    tasks = ["cellranger", "qc", "merge"]
    dag = DAGBuilder(tasks, dependencies)
    order = dag.topological_order()
    assert order.index("cellranger") < order.index("qc")
    assert order.index("qc") < order.index("merge")


def test_cycle_detection():
    dependencies = {"a": ["b"], "b": ["a"]}
    tasks = ["a", "b"]
    with pytest.raises(ValueError, match="[Cc]ycl"):
        DAGBuilder(tasks, dependencies)


def test_get_dependencies():
    dependencies = {"qc": ["cellranger"], "merge": ["qc"]}
    tasks = ["cellranger", "qc", "merge"]
    dag = DAGBuilder(tasks, dependencies)
    assert dag.get_dependencies("qc") == ["cellranger"]
    assert dag.get_dependencies("cellranger") == []
