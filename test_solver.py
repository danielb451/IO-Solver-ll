import unittest, math
from solver import *
class Tests(unittest.TestCase):
 def test_goals(self):
  for mode in ['prioritaria','ponderada']:
   a=goals(dict(variables=['x','y'],restricciones=[[1,1,'<=',10]],metas=[[1,0,'>=',6,1],[0,1,'>=',6,2]],modo=mode))
   self.assertAlmostEqual(sum(a['metrics'].values()),10)
 def test_network(self):
  d=dict(arcos=[['A','B',4],['A','C',2],['C','B',1],['B','D',3],['D','E',2],['B','E',8]],origen='A',destino='E',dirigida=False)
  for mode in ['ruta','arbol','comunicacion','flujo']:
   a=network(dict(d,modelo=mode)); self.assertTrue(a['metrics'])
   if mode=='ruta': self.assertEqual(a['metrics']['Distancia mínima'],8)
  a=network(dict(d,modelo='trasbordo',arcos=[['A','B',2,8],['B','E',1,8],['A','E',4,8]],balances=[['A',8],['E',-8]]))
  self.assertAlmostEqual(a['metrics']['Costo mínimo'],24)
 def test_dynamic(self):
  a=dynamic(dict(modelo='mochila',capacidad=5,datos=[['A',2,6],['B',3,8],['C',4,9]])); self.assertEqual(a['metrics']['Valor máximo'],14)
  a=dynamic(dict(modelo='recursos',capacidad=2,datos=[['A',0,4,5],['B',0,3,4]])); self.assertEqual(a['metrics']['Valor máximo'],7)
  a=dynamic(dict(modelo='red',capacidad=0,arcos=[['A','B',3],['B','C',2],['A','C',8]],origen='A',destino='C')); self.assertEqual(a['metrics']['Costo óptimo'],5)
 def test_decision(self):
  d=dict(tipo='beneficio',matriz=[['A',1,4],['B',3,2]],alfa=.6,probabilidades=[.5,.5])
  for mode in ['riesgo','incertidumbre']: self.assertTrue(decisions(dict(d,modelo=mode))['metrics'])
  self.assertEqual(decisions(dict(d,modelo='equilibrio',precio=100,variable=60,fijo=2000))['metrics']['Unidades'],50)
  self.assertAlmostEqual(decisions(dict(d,modelo='bayes',verosimilitud=[.8,.2]))['tables'][0]['rows'][0][-1],.8)
  self.assertEqual(decisions(dict(d,modelo='arbol',arbol=dict(nombre='raiz',tipo='decision',hijos=[dict(nombre='A',tipo='hoja',valor=4),dict(nombre='B',tipo='hoja',valor=8)])))['metrics']['Valor óptimo'],8)
 def test_markov(self):
  d=dict(estados=['A','B'],matriz=[[.8,.2],[.3,.7]],inicial=[.5,.5],periodos=1,destino=2,simulaciones=100,semilla=42)
  for mode in ['proyeccion','llegada','simulacion','estimar']:
   a=markov(dict(d,modelo=mode));self.assertAlmostEqual(a['metrics']['A'],.55)
 def test_queue(self):
  d={'lambda':12,'mu':5,'servidores':3,'capacidad':8,'n':3,'tiempo':.5,'c1':100,'c2':150,'maximo':20}
  a=queue(dict(d,modelo='optimo')); self.assertEqual(a['metrics']['Servidores óptimos (rango)'],4);self.assertAlmostEqual(a['metrics']['Costo total mínimo'],643.0564784053156)
  for mode in ['mms','mm1n','mmsn','mm1']:
   a=queue(dict(d,modelo=mode,**{'lambda':3})); self.assertAlmostEqual(a['metrics']['Wq']*a['metrics']['λ efectiva'],a['metrics']['Lq'])
  with self.assertRaises(ValueError):queue(dict(d,modelo='mm1'))
if __name__=='__main__':unittest.main()
