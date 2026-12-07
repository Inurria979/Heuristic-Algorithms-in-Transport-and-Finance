# Guion: introducción y experimento 1 (diapositivas 1–11)

Duración orientativa: 10–12 minutos. Entre corchetes, lo que hay que señalar en la diapositiva.
Al final, respuestas preparadas para las preguntas más probables.

---

## Diapositiva 1. Portada (≈ 30 s)

> En este trabajo tomamos el ejemplo de One-Max que vimos en clase, lo reproducimos con DEAP y
> ajustamos sus parámetros para superar la versión básica. Como aportación propia, comparamos la
> selección por torneo con una selección basada en aleatorización sesgada, BR, la misma idea que
> usamos en las simheurísticas.
>
> [Filas de bits] Esta es la idea del algoritmo: una población que, generación tras generación, se
> va llenando de unos.

## Diapositiva 2. El problema One-Max (≈ 45 s)

> Cada solución es una cadena de bits y su calidad, el fitness, es el número de unos. El óptimo es
> evidente, la cadena de todo unos, pero el algoritmo no lo sabe: solo ve el número que le devuelve
> la función de fitness.
>
> Por eso es el banco de pruebas clásico: sabemos exactamente cuándo se encuentra el óptimo y cuánto
> esfuerzo ha costado, que es lo que vamos a medir.

## Diapositiva 3. Cómo busca un algoritmo genético (≈ 1 min)

> Un GA mantiene una población de soluciones y la mejora por ciclos. [Señalar los cuatro iconos]
> Selecciona padres, los cruza, muta algunos bits y evalúa a los hijos.
>
> La pieza que más estudiamos es la selección, porque controla la **presión selectiva**: cuánto se
> favorece a los mejores. Si hay demasiada presión, todos se parecen enseguida y se pierde
> diversidad. Si hay muy poca, el algoritmo avanza a ciegas.
>
> Las otras dos piezas tienen papeles distintos. El cruce recombina lo que ya existe, pero no crea
> bits nuevos. La mutación es la única que puede recuperar un 1 que se ha perdido en toda la
> población.

## Diapositiva 4. Punto de partida (≈ 45 s)

> Primero reprodujimos el código de clase: 20 bits, 100 individuos, 50 generaciones, torneo de
> tamaño 3. [Gráfico] El mejor individuo llega a 20 en la generación 5 y la media se queda en torno
> a 19,8 hacia la generación 10, igual que en clase.
>
> Con 20 bits el problema se resuelve tan rápido que no deja margen para comparar configuraciones.
> Por eso, a partir de aquí, usamos cadenas de 100 bits.

## Diapositiva 5. Tres experimentos (≈ 1 min)

> El trabajo tiene tres experimentos, cada uno con una pregunta.
> Primero: ¿qué forma de elegir padres funciona mejor?
> Segundo: con los dos mejores métodos, ¿cuál es la mejor configuración del resto del algoritmo?
> Tercero: ¿la mejora es real, es decir, se mantiene con ejecuciones nuevas?
>
> [Recuadro inferior] En los tres medimos lo mismo: **cuántas evaluaciones de fitness hacen falta
> hasta encontrar el óptimo**. Cada configuración se ejecuta 30 veces con semillas distintas y
> comparamos la mediana. Contamos evaluaciones y no generaciones para poder comparar con justicia
> poblaciones de distinto tamaño.

## Diapositiva 6. Separador "01 Parent selection" (≈ 5 s)

> Empezamos por la selección de padres.

## Diapositiva 7. Tres formas de elegir padres (≈ 2 min, la más importante)

> En cada generación hay que elegir 100 padres entre los 100 individuos. Un mismo individuo puede
> salir varias veces y otro ninguna. Comparamos tres reglas.
>
> **Ruleta.** Cada individuo recibe una probabilidad proporcional a su fitness. El problema es que
> depende del **cociente** entre fitness. Al principio todos tienen unos 50 unos, así que el mejor,
> con unos 62, solo es un 25 % más probable que uno medio. Y empeora con el tiempo: entre 90 y 85
> la diferencia relativa es todavía menor. [Curva verde] Por eso la curva es casi plana: la ruleta
> apenas distingue al bueno del malo.
>
> **Torneo.** Para elegir cada padre se sacan k individuos al azar y gana el mejor. Con k igual a 1
> es una elección al azar. Al subir k, para ganar hay que ser el mejor de un grupo más grande, así
> que la probabilidad se concentra en los de arriba. Con 100 individuos, el mejor gana un 3 % de
> los torneos con k igual a 3 y casi un 10 % con k igual a 10.
>
> **BR.** Ordenamos la población y elegimos la posición con una distribución geométrica: el primero
> sale con probabilidad β, el segundo un poco menos, y así sucesivamente. β controla la presión de
> forma continua: con β cerca de 0 es casi uniforme y con β cerca de 1 es casi voraz.
>
> La diferencia de fondo: torneo y BR solo miran **quién es mejor**, el ranking. La ruleta mira
> **cuánto mejor** es cada uno. Si transformamos el fitness, por ejemplo elevándolo al cuadrado,
> torneo y BR eligen exactamente igual y la ruleta no.
>
> [Ojo: la figura compara BR β = 0.20 con torneo k = 3. El torneo equivalente a β = 0.20 tendría un
> k mucho mayor; con n = 100, k = 10 equivale a β ≈ 0.10.]

## Diapositiva 8. Qué se fija y qué se prueba (≈ 1 min)

> Para que cualquier diferencia se deba a la selección, todo lo demás queda fijo, con los valores de
> las transparencias de ajuste de clase: 100 bits y 100 individuos, cruce de dos puntos con
> probabilidad 0,9, probabilidad de mutación 0,9 y un bit cambiado de media por individuo mutado.
> Dejamos hasta 100 generaciones, el doble que en clase, para que los métodos lentos tengan tiempo.
>
> El 0,9 de mutación parece muy alto, pero es la probabilidad de que un individuo **entre** en la
> mutación. Dentro de él, cada bit cambia con probabilidad 1 entre 100. En la práctica, cada hijo
> cambia menos de un bit de cien: es una mutación suave, la tasa 1/L clásica.
>
> [Columna derecha] Probamos la ruleta, que no tiene parámetro; el torneo con k igual a 2, 3, 5 y
> 10; y BR con β desde 0,02 hasta 0,40. En los dos casos vamos de poca a mucha presión. Cada
> configuración se ejecuta 30 veces.

## Diapositiva 9. La ruleta se atasca (≈ 1 min)

> [Gráfico] Es el mejor fitness medio de las 30 ejecuciones en cada generación.
>
> Torneo y BR llegan al óptimo en todas las ejecuciones. La ruleta no llega en ninguna: sube
> despacio y se queda en unos 74 de 100. Con fitness tan parecidos, elige casi al azar, y el
> algoritmo se mueve casi por deriva.
>
> La configuración del curso, torneo de tamaño 3 [curva azul clara], sí llega, pero hacia la
> generación 35–40. Con más presión, k igual a 10 o β igual a 0,20 [curvas superpuestas], llega
> hacia la 25.

## Diapositiva 10. Más presión, menos esfuerzo (≈ 1 min 15 s)

> [Barras azules] En el torneo, al subir k el esfuerzo baja: de unas 5.700 evaluaciones con k igual
> a 2, a 3.560 con el valor del curso, y a unas 2.480 con k igual a 10. Cada aumento de k ayuda un
> poco menos.
>
> [Barras naranjas] En BR ocurre lo mismo con β. El mejor valor es 0,20, con unas 2.280
> evaluaciones. Por encima ya no mejora: 0,40 da prácticamente lo mismo.
>
> Los dos métodos recorren el mismo rango de presiones y llegan al mismo límite inferior de
> esfuerzo: β 0,02 se comporta como k igual a 2, y β 0,10 como k igual a 10. Hay una regla
> aproximada que lo explica: β ≈ k/n.
>
> Frente a la configuración del curso, BR con β igual a 0,20 ahorra un 36 %, con una diferencia
> significativa según el test de Mann-Whitney (p < 0,001). Frente al mejor torneo va un 8 % por
> delante, pero con p ≈ 0,12, que no es significativo.

## Diapositiva 11. Conclusiones del experimento 1 (≈ 1 min)

> Tres conclusiones.
>
> **La ruleta se descarta.** Ninguna de sus 30 ejecuciones llega al óptimo: con fitness tan
> parecidos no distingue al bueno del malo.
>
> **Más presión ayuda.** One-Max no tiene óptimos locales, así que favorecer a los mejores nunca
> lleva a un callejón sin salida. Con k igual a 10 hacen falta un 30 % menos de evaluaciones que con
> el valor del curso. En un problema con trampas, por ejemplo la mochila, tanta presión podría
> provocar convergencia prematura.
>
> **BR y torneo están prácticamente empatados.** BR va un 8 % por delante, sin significación
> estadística. Los dos pasan al ajuste completo como finalistas: BR con β igual a 0,20 y torneo con
> k igual a 10.

---

## Preguntas probables y respuestas

**¿No es demasiado alta una mutación de 0,9? ¿No diluye el efecto de la selección?**
No. `mutpb` = 0,9 es la probabilidad de mutar al individuo, pero cada bit cambia con probabilidad
1/L: de media, 0,9 bits por hijo. Cada hijo conserva el 99 % del material de padres que eligió la
selección. Además, los datos lo muestran: con la misma mutación, la ruleta tiene un 0 % de éxito y
el torneo un 100 %, y de k = 2 a k = 10 el esfuerzo se reduce casi a la mitad. Lo que sí diluiría
la selección es un `indpb` alto, por ejemplo 0,5, que convierte a cada hijo en una cadena casi
aleatoria. Cerca del óptimo casi todas las mutaciones empeoran al individuo, así que la mutación
hace la selección más necesaria, no menos.

**¿Para qué hace falta la mutación si ya hay cruce?**
El cruce solo recombina bits que ya existen. Si en una posición todos los individuos tienen un 0,
ningún cruce puede recuperar el 1. Los últimos bits hasta llegar a 100 casi siempre los pone la
mutación.

**¿La ruleta es como un softmax del fitness?**
Se parecen en que las dos miran el valor del fitness, pero la ruleta depende de cocientes y el
softmax de diferencias. En One-Max la diferencia entre el mejor y uno medio se mantiene en unos
pocos unos mientras el nivel sube de 50 a 100. Por eso la ruleta pierde presión con el tiempo y un
softmax (selección de Boltzmann) la mantendría, regulada con la temperatura T. De hecho, la ruleta
equivale a un softmax con T = 1 aplicado a ln f. Usamos softmax como regla de aleatorización en
GRASP y en TOP.

**¿En qué se diferencian torneo y BR, si los dos se basan en el ranking?**
Las curvas de probabilidad por posición son casi iguales, y el torneo se comporta como un BR con
β ≈ k/n. Hay tres diferencias:
1. k es entero y β es continuo.
2. Escalan distinto con el tamaño de la población. BR fija **cuántos** individuos de arriba son
   padres: con β = 0,20, el 90 % de los padres sale de los ≈ 10 primeros, sea cual sea n. El torneo
   fija **qué porcentaje**: con k = 10, el 90 % de los padres sale del 21 % superior, sea cual sea
   n. Por eso, si cambia la población, en BR hay que reajustar β.
3. Coste y empates. BR ordena la población, O(n log n); el torneo solo hace k comparaciones por
   padre y reparte la probabilidad por igual entre individuos empatados.

**¿Por qué el test de Mann-Whitney?**
No supone normalidad y compara 30 frente a 30 ejecuciones. Usamos la mediana porque es robusta ante
ejecuciones raras.

**¿No hay sesgo al elegir el mejor β y el mejor k con las mismas semillas con que se comparan?**
Un poco, sí. Por eso el experimento 3 valida la comparación con 50 semillas nuevas que no se usaron
en el ajuste.

**¿Evaluaciones o generaciones?**
En este experimento casi coinciden: con cruce y mutación a 0,9 se evalúan unos 99 individuos por
generación, así que las evaluaciones son ≈ 100 × generaciones. La diferencia importa en el
experimento 2, donde cambia el tamaño de la población.
