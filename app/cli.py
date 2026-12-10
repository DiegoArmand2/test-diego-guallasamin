"""CLI sin base de datos: python -m app.cli conciliar facturas.csv pagos.csv -o resultado.csv"""

import argparse
import sys
from pathlib import Path

from app.application.conciliar import conciliar_archivos
from app.application.exportar import dinero, exportar_csv
from app.domain.lectura import ColumnasFaltantes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="comando", required=True)
    c = sub.add_parser("conciliar", help="concilia facturas y pagos y exporta resultado.csv")
    c.add_argument("facturas", type=Path)
    c.add_argument("pagos", type=Path)
    c.add_argument("-o", "--salida", type=Path, default=Path("resultado.csv"))
    args = parser.parse_args(argv)
    try:
        resultado = conciliar_archivos(args.facturas.read_bytes(), args.pagos.read_bytes())
    except ColumnasFaltantes as error:
        print(error, file=sys.stderr)
        return 2
    args.salida.write_text(exportar_csv(resultado), encoding="utf-8", newline="")
    for r in resultado.facturas:
        motivo = f" ({'; '.join(r.motivos)})" if r.motivos else ""
        print(f"{r.factura.factura:20} {r.estado.value:15} cobrado={dinero(r.cobrado)}{motivo}")
    for p in resultado.pagos_sin_factura:
        print(f"SIN FACTURA: {p.transaccion} {p.referencia} {p.moneda} {dinero(p.monto)}")
    for f in resultado.filas_invalidas:
        print(f"FILA INVALIDA: {f.archivo}:{f.linea} {f.motivo}")
    for moneda, t in resultado.totales.items():
        print(
            f"{moneda}: cobrado={dinero(t.cobrado)} comisiones={dinero(t.comisiones)} "
            f"saldo={dinero(t.saldo)}"
        )
    print(f"-> {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
