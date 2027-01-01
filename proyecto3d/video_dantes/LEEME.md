Anuncio vertical de Dante's Servicios Digitales (41 s).
1. `python ../motor/luo.py <sets>` crea el modelo nuevo de Luo (`luo2.npz`); `exporta.py nucleo|tienda` hornea los escenarios.
2. `python voz.py <carpeta>`, `python anuncio.py render <carpeta> <parte> <total>`, `python sonido.py <carpeta> <cortes>`.
Con `luo2.npz` en la carpeta de escenarios, cualquier video usa al Luo nuevo; sin él, el anterior.
