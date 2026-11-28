from typing import TypedDict

from domain.model.report import Report
from infrastructure.output.postgresql.entity.report_entity import ReportEntity


class ReportPdfSnapshot(TypedDict):
    report_number: str
    report_date: str
    details: list[list[str]]
    results: list[list[str]]


def snapshot_report(report: Report | ReportEntity) -> ReportPdfSnapshot:
    sample = report.sample
    report_date = report.report_date.strftime("%d/%m/%Y")
    return {
        "report_number": report.report_number,
        "report_date": report_date,
        "details": [
            ["Dirigido a", sample.client.name],
            ["Código de muestra", sample.sample_code],
            ["Tipo de muestra", sample.sample_type.name],
            ["Muestra y lugar de toma", sample.sample_location],
            ["Responsable de la toma", sample.responsable],
            ["Fecha de toma", sample.get_sample_date.strftime("%d/%m/%Y")],
            ["Fecha de recepción", sample.reception_date.strftime("%d/%m/%Y")],
            ["Fecha de análisis", sample.analysis_date.strftime("%d/%m/%Y")],
            ["Fecha del informe", report_date],
        ],
        "results": [
            [
                test.analyte.name,
                test.analysis_method.name,
                test.result,
                test.criteria.name,
            ]
            for test in report.tests
        ],
    }
