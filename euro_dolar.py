import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

def descargar_datos_históricos(simbolo, timeframe, numero_velas):
    if not mt5.initialize():
        print("Fallo al iniciar MT5", mt5.last_error())
        return None
    rates = mt5.copy_rates_from_pos(simbolo, timeframe, 0, numero_velas)
    mt5.shutdown()
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    return df


SYMBOL = "EURUSD"
TIMEFRAME = mt5.TIMEFRAME_M15 
CANTIDAD = 5000  

# 1. Obtener datos
datos = descargar_datos_históricos(SYMBOL, TIMEFRAME, CANTIDAD)

if datos is not None:

    datos['SMA_200'] = datos['close'].rolling(window=200).mean()


    datos['max_reciente'] = datos['high'].rolling(window=20).max().shift(1)


    datos['hora'] = datos['time'].dt.hour
    filtro_horario = (datos['hora'] >= 8) & (datos['hora'] <= 12)


    datos['señal_compra'] = (datos['close'] > datos['max_reciente']) & \
                            (datos['close'] > datos['SMA_200']) & \
                            filtro_horario


    STOP_LOSS_PIPS = 0.0020  
    TAKE_PROFIT_PIPS = 0.0040 

    def simular_backtest(df):
        balance = 1000  
        posicion_abierta = False
        precio_entrada = 0
        sl, tp = 0, 0
        historial = []

        for i in range(len(df)):

            if df.loc[i, 'señal_compra'] and not posicion_abierta:
                posicion_abierta = True
                precio_entrada = df.loc[i, 'close']
                sl = precio_entrada - STOP_LOSS_PIPS
                tp = precio_entrada + TAKE_PROFIT_PIPS
                

            elif posicion_abierta:
                if df.loc[i, 'high'] >= tp:
                    balance += 20 
                    historial.append('WIN')
                    posicion_abierta = False
                elif df.loc[i, 'low'] <= sl:
                    balance -= 10 
                    historial.append('LOSS')
                    posicion_abierta = False

        return balance, historial


    balance_final, historial = simular_backtest(datos)

    wins = historial.count('WIN')
    losses = historial.count('LOSS')
    win_rate = (wins / len(historial) * 100) if len(historial) > 0 else 0

    print(f"\n--- RESULTADOS PARA {SYMBOL} ---")
    print(f"Balance Final: ${balance_final:.2f}")
    print(f"Operaciones Totales: {len(historial)}")
    print(f"Efectividad (Win Rate): {win_rate:.2f}%")
    print(f"Ganadas: {wins} | Perdidas: {losses}")