"""Cuentas del negocio a partir de registro.json (lo que apuntáis en la web).

registro.json:
  compras:     [{id, modelo, capacidad, precio_compra, reparaciones, gasolina, otros, fecha_compra,
                 precio_venta, fecha_venta, publicado: {precio, url, fecha}, ...}]
  movimientos: [{id, fecha, quien, tipo: 'aporte'|'retirada', importe, nota}]
  gastos:      [{id, fecha, quien, concepto, categoria, importe, pagado: 'caja'|'bolsillo', nota}]
  meses:       {'2026-10': {'presupuesto': 600}}
  ajustes:     {'extra': 200}      # lo que podéis poner de más si sale un chollo caro
"""
import statistics
from datetime import date


def _n(v):
    try:
        return float(v) if v not in (None, '') else 0.0
    except (TypeError, ValueError):
        return 0.0


def coste(c):
    return (_n(c.get('precio_compra')) + sum(_n(r.get('coste')) for r in c.get('reparaciones') or [])
            + _n(c.get('gasolina')) + _n(c.get('otros')))


def vendida(c):
    return c.get('precio_venta') not in (None, '')


def resumen(registro):
    """Caja disponible, dinero total, aportado, beneficio... None si aún no habéis apuntado aportes."""
    registro = registro or {}
    movs = registro.get('movimientos') or []
    if not movs:
        return None
    compras = [c for c in registro.get('compras') or [] if c.get('modelo')]
    gastos = registro.get('gastos') or []
    sig = {'aporte': 1, 'prestamo': 1, 'retirada': -1, 'devolucion': -1}
    prestamos = sum(_n(m.get('importe')) * sig.get(m.get('tipo'), -1) for m in movs if m.get('tipo') in ('prestamo', 'devolucion'))
    aportado = (sum(_n(m.get('importe')) * sig.get(m.get('tipo'), -1) for m in movs if m.get('tipo') not in ('prestamo', 'devolucion'))
                + sum(_n(g.get('importe')) for g in gastos if g.get('pagado') == 'bolsillo'))   # lo que uno paga de su bolsillo cuenta como aporte suyo
    gastado = sum(coste(c) for c in compras) + sum(_n(g.get('importe')) for g in gastos)
    ingresado = sum(_n(c['precio_venta']) for c in compras if vendida(c))
    stock = [c for c in compras if not vendida(c)]
    v = va(registro)
    hoy = date.today().isoformat()
    deuda = sum(_n(x.get('importe')) for pl in registro.get('plazos') or [] for x in pl.get('pagos') or [] if not x.get('pagado'))   # sale de la caja al marcarlo cobrado
    klarna = sum(_n(g.get('importe')) for g in gastos if g.get('categoria') == 'Klarna')   # pagar Klarna no es gasto, es pagar stock
    caja = aportado + prestamos - gastado + ingresado - v['invertido'] + v['ingresado'] + deuda     # lo que falta por pagar a plazos sigue en la caja
    en_stock = sum(coste(c) for c in stock) + v['valor_stock']
    extra = _n((registro.get('ajustes') or {}).get('extra'))
    return {'caja': round(caja, 2), 'aportado': round(aportado, 2), 'en_stock': round(en_stock, 2),
            'total': round(caja + en_stock - max(0, deuda - klarna), 2), 'deuda': round(max(0, deuda - klarna), 2), 'extra': extra, 'disponible': round(caja + extra, 2),
            'gastos': round(sum(_n(g.get('importe')) for g in gastos) - klarna, 2),
            'beneficio': round(sum(_n(c['precio_venta']) - coste(c) for c in compras if vendida(c)) - sum(_n(g.get('importe')) for g in gastos)
                               + klarna + v['beneficio'], 2)}


def va(registro):
    """Cuentas del negocio de bebidas VA (comparte la caja con los móviles)."""
    d = (registro or {}).get('va') or {}
    comp, coste_p = {}, {}
    for k in d.get('cajas') or []:
        comp[k.get('producto')] = comp.get(k.get('producto'), 0) + _n(k.get('cajas')) * _n(k.get('unidades'))
        coste_p[k.get('producto')] = coste_p.get(k.get('producto'), 0) + _n(k.get('total'))
    cu = {p: coste_p[p] / comp[p] for p in comp if comp[p]}
    vend = [x for x in d.get('ventas') or [] if x.get('estado') == 'vendido']
    ingresado = sum(_n(x.get('unidades')) * _n(x.get('precio')) for x in vend)
    beneficio = sum(_n(x.get('unidades')) * (_n(x.get('precio')) - cu.get(x.get('producto'), 0)) for x in vend)
    vendidas = {}
    for x in vend:
        vendidas[x.get('producto')] = vendidas.get(x.get('producto'), 0) + _n(x.get('unidades'))
    valor = sum((comp[p] - vendidas.get(p, 0)) * cu.get(p, 0) for p in comp)
    return {'invertido': sum(coste_p.values()), 'ingresado': ingresado, 'beneficio': beneficio, 'valor_stock': valor}


def objetivo(registro, mes=None):
    """Objetivo realista de beneficio para el mes, según el presupuesto y cómo os va."""
    registro = registro or {}
    mes = mes or date.today().strftime('%Y-%m')
    r = resumen(registro) or {}
    presupuesto = _n(((registro.get('meses') or {}).get(mes) or {}).get('presupuesto')) or r.get('total') or 0
    vend = [c for c in registro.get('compras') or [] if vendida(c) and c.get('modelo')]
    if len(vend) >= 3:
        margen = sum(_n(c['precio_venta']) - coste(c) for c in vend) / max(1, sum(coste(c) for c in vend))
        dias = [(date.fromisoformat(c['fecha_venta']) - date.fromisoformat(c['fecha_compra'])).days
                for c in vend if c.get('fecha_venta') and c.get('fecha_compra')]
        ciclo = (statistics.mean(dias) if dias else 10) + 4
    else:
        margen, ciclo = 0.15, 14
    vueltas = max(1.0, min(4.0, 30 / ciclo))
    teorico = presupuesto * max(margen, 0.05) * vueltas
    return {'mes': mes, 'presupuesto': presupuesto, 'margen': round(margen, 3), 'vueltas': round(vueltas, 1),
            'minimo': round(teorico * 0.5 / 5) * 5, 'realista': round(teorico * 0.8 / 5) * 5, 'ambicioso': round(teorico * 1.25 / 5) * 5}
