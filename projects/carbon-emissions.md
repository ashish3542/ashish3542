# Did switching to EVs increase carbon emissions?

Our Louisiana Tech team studied a simulated city where emissions rose after 10,000 gasoline cars were replaced with electric vehicles. We wanted to know whether switching those vehicles back would have reduced the total footprint.

## Comparing the two scenarios

Charging the EVs added an estimated 22.07 kilotonnes of grid CO₂. Switching back would remove that demand, but it would also bring back gasoline emissions. Under the two gasoline scenarios we evaluated, switching back **increased total modeled emissions by 13.51 to 23.96 kilotonnes**.

That result depends on assumptions about gasoline use and electricity generation. A rise in emissions after the switch alone cannot establish what caused it.

## How we checked the model

We used 17,520 hourly observations from 2022 and 2023. We trained on earlier hours and validated on later ones in five expanding folds within 2022. This kept future observations out of each training window.

Gradient boosting edged out random forest by just 0.18 tonnes per hour. The gap was small compared with the variation across the five validation windows.

| Model | Mean validation RMSE (tonnes CO₂ per hour) | Standard deviation across folds |
| --- | ---: | ---: |
| Gradient boosting | 45.41 | 16.42 |
| Random forest | 45.59 | 18.76 |
| Decision tree | 47.59 | 17.35 |
| Linear regression | 59.57 | 27.72 |

We used gradient boosting for the 2023 evaluation.

| Evaluation | Result |
| --- | ---: |
| 2023 RMSE | 35.66 tonnes CO₂ per hour |
| 2023 mean absolute error | 27.09 tonnes CO₂ per hour |
| 2023 R² | 0.900 |

We had seen the 2023 data earlier in the project. These numbers describe performance on a later year. They cannot establish how accurately the model predicts a change in transportation policy.

This summary covers collaborative coursework. The team notebooks and course datasets remain private.
