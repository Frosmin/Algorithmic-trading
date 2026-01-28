import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timedelta


inicio = datetime(2024, 1, 1)  # 1 de enero de 2024
fin = datetime.now()           

def obtener_datos_rango(simbolo, timeframe, fecha_inicio, fecha_fin):
    rates = mt5.copy_rates_range(simbolo, timeframe, fecha_inicio, fecha_fin)
    if rates is None or len(rates) == 0:
        print(f"No se pudieron obtener datos para {timeframe}")
        return pd.DataFrame()
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    return df

if not mt5.initialize():
    quit()

print(f"Descargando historial desde {inicio.date()}...")


df_m15 = obtener_datos_rango("EURUSD", mt5.TIMEFRAME_M15, inicio, fin)
df_h4 = obtener_datos_rango("EURUSD", mt5.TIMEFRAME_H4, inicio, fin)

if not df_m15.empty and not df_h4.empty:
    # 1. Filtro H4: SMA 200
    df_h4['SMA200_H4'] = df_h4['close'].rolling(window=200).mean()


    df_m15 = df_m15.sort_values('time')
    df_h4 = df_h4.sort_values('time')
    df_final = pd.merge_asof(df_m15, df_h4[['time', 'SMA200_H4']], on='time', direction='backward')


    df_final['max_20'] = df_final['high'].rolling(window=20).max().shift(1)

    df_final['hora'] = df_final['time'].dt.hour
    df_final['signal'] = (df_final['close'] > df_final['max_20']) & \
                         (df_final['close'] > df_final['SMA200_H4']) & \
                         (df_final['hora'] >= 8) & (df_final['hora'] <= 12)


    balance = 1000
    historial = []
    posicion = False
    
    for i in range(len(df_final)):
        if df_final.loc[i, 'signal'] and not posicion:
            posicion = True
            precio_entrada = df_final.loc[i, 'close']
            sl = precio_entrada - 0.0025 
            tp = precio_entrada + 0.0075 
        elif posicion:
            if df_final.loc[i, 'high'] >= tp:
                balance += 30
                historial.append(1)
                posicion = False
            elif df_final.loc[i, 'low'] <= sl:
                balance -= 10
                historial.append(0)
                posicion = False

    print(f"\n--- RESULTADOS 1 AÑO (EUR/USD) ---")
    print(f"Velas procesadas: {len(df_final)}")
    print(f"Balance Final: ${balance:.2f}")
    if historial:
        win_rate = (sum(historial)/len(historial))*100
        print(f"Win Rate: {win_rate:.2f}%")
        print(f"Total Operaciones: {len(historial)}")

mt5.shutdown()