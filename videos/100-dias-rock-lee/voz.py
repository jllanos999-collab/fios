"""Graba la narracion con tiempos por palabra: python voz.py CARPETA [linea...]  (ElevenLabs, voz Brian). Con --cuenta solo suma caracteres."""
import sys, os, importlib.util
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('voz_mc', os.path.join(AQUI, '..', '100-dias-minecraft', 'voz.py')); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
V.LINEAS = LINEAS = {
    'h1': 'Este niño tiene un brazo y una pierna destrozados. Y se escapó del hospital para hacer doscientas lagartijas.', 'h2': 'Se desmayó en la ciento noventa y nueve.', 'h3': 'Este tipo hizo seis.', 'h4': 'Tiene cien días.',
    's1': 'Lee no sabe ninjutsu ni genjutsu. Solo taijutsu. Y así es su semana.', 's2': 'Lunes, lagartijas. Martes, vueltas. Miércoles, tronco. Jueves, patadas. Viernes, vueltas, pero de manos. Sábado, todo junto.', 's3': '¿Y el domingo? Si falló en algo... el doble.',
    'a1': 'Semana uno: lagartijas. Récord del humano: seis.', 'a2': 'Lee tiene una regla: si no cumple, se castiga con algo peor.', 'a3': 'A un chico de dieciséis le bastaron cincuenta diarias, tres días seguidos, para acabar en el hospital: el músculo se deshace y pasa a la sangre.', 'a4': 'Versión humana: pocas, bien hechas, un día sí y un día no. Cierre de semana: diez.',
    'b1': 'Semana tres: vueltas a la aldea. El humano aguanta dos minutos.', 'b2': 'A Lee, las vueltas se las ponen de castigo. Y sonríe.', 'b3': 'Correr diario desde cero no te hace ninja: te puede dejar las espinillas ardiendo.', 'b4': 'Versión humana: correr, caminar, correr. Cierre: diez minutos sin parar.',
    'c1': 'Semana cinco: el secreto de Lee.', 'c2': 'Cuando se las quitó contra Gaara... rompieron el piso.', 'c3': 'Correr con once kilos encima ya sube las señales de riesgo de fractura en la tibia.', 'c4': 'Versión humana: medio kilo por tobillo, y caminando. Cierre: se las quita... y por fin salta la cerca.',
    'd1': 'Semana siete: golpear un tronco. El humano pega una vez.', 'd2': 'Debajo de las vendas, Lee tiene las manos cosidas de tanto entrenar.', 'd3': 'Primero se abre la piel. Y con un mal golpe, truena el hueso del meñique.', 'd4': 'Versión humana: vendas, guantes y saco. Cierre: treinta golpes sin bajar la guardia.',
    'e1': 'Semana nueve: Remolino de la Hoja. El humano sube la pierna hasta... la rodilla.', 'e2': 'Una patada alta para que te cubras, y una baja que no ves venir. Ni Sasuke, con Sharingan, la pudo parar.', 'e3': 'Pero patear de más te puede rasgar atrás del muslo. Hay bailarines que tardaron casi un año en recuperarse.', 'e4': 'Versión humana: patear hasta donde controlas. Cierre: a la cintura, y sin caerse.',
    'f1': 'Semana doce: las Ocho Puertas. El cuerpo se guarda parte de su fuerza; las puertas quitan el freno.', 'f2': 'Lee abrió cinco a los trece años.', 'f3': 'Le costó los huesos y los músculos. La octava cuesta la vida.', 'f4': 'El humano abre una.', 'f5': 'Aunque el freno sí se afloja entrenando: al principio te haces fuerte porque tu cerebro aprende a usar más músculo.', 'f6': 'Cierre: carga a Lee en la espalda. Con pesas.',
    'g1': 'Día cien. El mismo pasto.', 'g2': 'El primer día hizo seis. Hoy hace cuarenta seguidas.', 'g3': 'Descansa. Sigue. Descansa. Sigue.', 'g4': 'Ciento noventa y ocho. Ciento noventa y nueve.', 'g5': 'Doscientas.', 'g6': 'Lee no es un genio. Es un genio del esfuerzo. Y eso sí se puede copiar.', 'g7': 'Bueno. Un día sí, un día no.'}

if __name__ == '__main__':
    out = sys.argv[1]; q = [x for x in sys.argv[2:] if x[0] != '-']; os.makedirs(out, exist_ok=True); print('caracteres', sum(len(LINEAS[k]) for k in q or LINEAS))
    if '--cuenta' not in sys.argv:
        with ThreadPoolExecutor(2) as ex: list(ex.map(lambda k: V.linea(out, k), q or LINEAS))
