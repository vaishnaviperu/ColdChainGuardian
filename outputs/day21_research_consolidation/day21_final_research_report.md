# ColdChain Guardian: Research Consolidation Report

Generated: 2026-12-29 16:37

## 1. Research overview

ColdChain Guardian is a software-based intelligent cold-chain
monitoring and decision-support research project.

The research uses real strawberry cold-chain transportation
sensor observations to investigate early warning of future
risk-level transitions.

The logistics network and autonomous recovery environment
are simulated. The real dataset is not pharmaceutical-specific
and does not represent Bengaluru-specific transport conditions.

## 2. Research question

Does incorporating historical sensor patterns and predictive
risk assessment improve early warning and recovery decisions
compared with a simple baseline?

## 3. Dataset

- Dataset: Professor29/Cold-Chain-Transportation-Strawberry
- Observations in the original processed dataset: 14,398
- Shipments: S1–S6
- Sensor positions: 9
- Early-warning cohort: 2,523 observations
- Positive target observations: 214
- Negative target observations: 2,309
- Positive prevalence: approximately 8.48%

The target represents a future risk-level outcome.
It must not be interpreted as independently verified
physical product damage.

## 4. Experimental methodology

The research included:

1. Dataset exploration and preprocessing.
2. Leave-one-shipment-out baseline evaluation.
3. Threshold optimisation.
4. Advanced model comparison.
5. Event-level evaluation.
6. Warning-window robustness.
7. Model explainability.
8. Permutation feature importance.
9. Shipment-level error analysis.
10. Distribution shift analysis.
11. Class-conditional feature analysis.
12. Probability calibration.
13. Nested calibration comparison.
14. Calibrated decision analysis.
15. Threshold sensitivity.
16. Event-level threshold analysis.
17. Alert burden analysis.
18. Temporal validation.
19. Temporal error analysis.
20. Coverage-aware event evaluation.

## 5. Day 19: Temporal validation

The chronological experiment used a 70/30 within-shipment split
with a 120-minute purge before each test period.

The model was trained on pooled earlier observations from
all six shipments.

This is a pooled temporal evaluation, not an unseen-shipment
generalisation experiment.


### Temporal model comparison

 rows  positive_rate  accuracy  balanced_accuracy  precision   recall       f1       f2  average_precision  true_positives  false_positives  true_negatives  false_negatives               model
  760       0.140789  0.859211           0.500000   0.000000 0.000000 0.000000 0.000000           0.140789               0                0             653              107               Dummy
  760       0.140789  0.877632           0.655286   0.616667 0.345794 0.443114 0.379098           0.532058              37               23             630               70 Logistic Regression

## 6. Day 20: Temporal error analysis

The temporal Logistic Regression evaluation produced:

- Test observations: 760
- True positives: 37
- True negatives: 630
- False positives: 23
- False negatives: 70
- Precision: 61.67%
- Recall: 34.58%

The model produced relatively few false positives but missed
a substantial proportion of positive observations at the
0.50 classification threshold.


 total_observations  true_positives  true_negatives  false_positives  false_negatives  precision   recall  false_positive_rate  false_negative_rate
                760              37             630               23               70   0.616667 0.345794             0.035222             0.654206

## 7. Coverage-aware event evaluation

Event evaluation was restricted to the 120-minute period
before reconstructed risk-level transitions.

Only events with all 12 expected observations were included
in the primary detection-rate calculation.

Partially observed and unavailable windows were reported
separately rather than treated as model failures.


shipment_id         event_onset     coverage_status  observations_available  event_detected  lead_time_minutes
         S1 2019-03-18 05:20:00     Fully evaluable                      12            True              120.0
         S1 2019-03-25 03:50:00     Fully evaluable                      12           False                NaN
         S2 2019-04-05 11:40:00     Fully evaluable                      12            True              120.0
         S2 2019-04-05 14:30:00 Partially evaluable                      11            True              110.0
         S2 2019-04-06 00:40:00 Partially evaluable                       9            True               90.0
         S3 2019-07-09 14:00:00       Not evaluable                       0           False                NaN
         S3 2019-07-09 17:50:00       Not evaluable                       0           False                NaN
         S3 2019-07-10 15:20:00       Not evaluable                       0           False                NaN
         S3 2019-07-11 11:20:00       Not evaluable                       0           False                NaN
         S3 2019-07-11 23:30:00       Not evaluable                       0           False                NaN
         S3 2019-07-12 17:40:00       Not evaluable                       0           False                NaN
         S3 2019-07-13 08:30:00       Not evaluable                       0           False                NaN
         S3 2019-07-15 03:10:00     Fully evaluable                      12            True               20.0
         S4 2019-07-11 10:40:00       Not evaluable                       0           False                NaN
         S4 2019-07-13 03:30:00     Fully evaluable                      12            True               20.0
         S5 2019-07-10 15:00:00       Not evaluable                       0           False                NaN
         S5 2019-07-12 11:40:00       Not evaluable                       0           False                NaN
         S5 2019-07-17 01:20:00     Fully evaluable                      12            True              120.0
         S6 2019-07-10 14:50:00       Not evaluable                       0           False                NaN
         S6 2019-07-11 22:40:00 Partially evaluable                       3            True               20.0
         S6 2019-07-13 23:30:00     Fully evaluable                      12            True               30.0

## 8. Earlier experiment outputs

The following tables are included when their source files
are available.

### Day 2: LOSO baseline comparison


              model  accuracy  balanced_accuracy  macro_f1  positive_precision  positive_recall  positive_f1   pr_auc
              Dummy  0.915180           0.500000  0.477856            0.000000         0.000000     0.000000 0.084820
Logistic Regression  0.743559           0.696663  0.570327            0.193777         0.640187     0.297503 0.297275
      Random Forest  0.871978           0.629030  0.618906            0.284585         0.336449     0.308351 0.272414

### Day 6: Event-level comparison


              model     strategy  actual_events  detected_events  missed_events  event_recall  alert_episodes  matched_alert_episodes  false_alert_episodes  redundant_alert_episodes  mean_lead_time_minutes  median_lead_time_minutes
Logistic Regression   Fixed 0.50             21               20              1      0.952381              50                      20                    22                         8               88.000000                     115.0
Logistic Regression Nested tuned             21               20              1      0.952381              55                      20                    30                         5               99.500000                     120.0
      Random Forest   Fixed 0.50             21               15              6      0.714286              38                      15                    18                         5               67.333333                      70.0
      Random Forest Nested tuned             21               20              1      0.952381              71                      20                    45                         6               85.000000                     110.0
        Extra Trees   Fixed 0.50             21               19              2      0.904762              43                      19                    18                         6               62.105263                      40.0
        Extra Trees Nested tuned             21               19              2      0.904762              49                      19                    25                         5               73.157895                      90.0

### Day 14: Calibration comparison


 rows  positive_rate  mean_predicted_probability  average_precision  brier_score  log_loss      ece        method shipment
 2523       0.084820                    0.346626           0.299144     0.179349  0.583715 0.261806      Original   POOLED
  569       0.042179                    0.280376           0.190153     0.165237  0.538515 0.263144      Original       S1
  188       0.170213                    0.275143           0.480908     0.120293  0.605056 0.104930      Original       S2
  582       0.134021                    0.571371           0.286149     0.363188  1.066758 0.437351      Original       S3
  411       0.058394                    0.259089           0.268684     0.105824  0.359030 0.200695      Original       S4
  509       0.055010                    0.298260           0.524790     0.100780  0.372798 0.243251      Original       S5
  264       0.106061                    0.274383           0.477542     0.112487  0.357498 0.168323      Original       S6
 2523       0.084820                    0.081902           0.308803     0.070522  0.257308 0.031134 Platt Scaling   POOLED
  569       0.042179                    0.073499           0.190153     0.039723  0.183945 0.051158 Platt Scaling       S1
  188       0.170213                    0.082031           0.480908     0.145811  0.447454 0.129244 Platt Scaling       S2
  582       0.134021                    0.102171           0.286149     0.109929  0.371323 0.033861 Platt Scaling       S3
  411       0.058394                    0.066379           0.268684     0.051203  0.198054 0.049300 Platt Scaling       S4
  509       0.055010                    0.081545           0.524790     0.044112  0.180252 0.084540 Platt Scaling       S5
  264       0.106061                    0.080088           0.477542     0.077407  0.269483 0.081745 Platt Scaling       S6
 2523       0.084820                    0.092846           0.225697     0.071878  0.300395 0.019623      Isotonic   POOLED
  569       0.042179                    0.096220           0.111643     0.050774  0.407774 0.079143      Isotonic       S1
  188       0.170213                    0.083607           0.470126     0.138170  0.415993 0.107387      Isotonic       S2
  582       0.134021                    0.143678           0.239391     0.108551  0.369525 0.016843      Isotonic       S3
  411       0.058394                    0.062637           0.153763     0.051838  0.205744 0.018356      Isotonic       S4
  509       0.055010                    0.070909           0.452297     0.041962  0.154240 0.048156      Isotonic       S5
  264       0.106061                    0.069422           0.403662     0.078185  0.263389 0.036639      Isotonic       S6

### Day 17: Event threshold comparison


                 strategy  actual_events  detected_events  missed_events  event_recall  alert_episodes  false_alert_episodes  redundant_alert_episodes  mean_lead_time_minutes  median_lead_time_minutes
      Original Fixed 0.50             21               20              1      0.952381              50                    22                         8                    88.0                     115.0
     Original Pooled 0.39             21               20              1      0.952381              50                    25                         5                    99.0                     120.0
Original Nested Threshold             21               20              1      0.952381              55                    30                         5                    99.5                     120.0
   Platt Nested Threshold             21               20              1      0.952381              52                    27                         5                    99.5                     120.0

### Day 18: Alert burden comparison


                 strategy  total_observations  total_alert_episodes  matched_episodes  false_alert_episodes  redundant_alert_episodes  false_alerts_per_100_observations  matched_episode_percentage  false_episode_percentage  redundant_episode_percentage  total_alert_observations  mean_episode_duration_minutes  median_episode_duration_minutes  mean_observations_per_episode
      original_fixed_0.50                2523                    50                20                    22                         8                           0.871978                   40.000000                 44.000000                     16.000000                       707                     131.800000                             30.0                      14.140000
     original_pooled_0.39                2523                    50                20                    25                         5                           0.990884                   40.000000                 50.000000                     10.000000                       905                     172.600000                             60.0                      18.100000
original_nested_threshold                2523                    55                20                    30                         5                           1.189061                   36.363636                 54.545455                      9.090909                      1034                     178.909091                             60.0                      18.800000
   platt_nested_threshold                2523                    52                20                    27                         5                           1.070155                   38.461538                 51.923077                      9.615385                      1080                     198.461538                             60.0                      20.769231

## 9. Research findings

The experiments indicate:

1. Class imbalance makes accuracy alone insufficient.
2. Shipment-level heterogeneity affects model performance.
3. Threshold selection creates a trade-off between recall
   and false-alert burden.
4. Calibration improves probability interpretation but does
   not automatically improve classification decisions.
5. Spatial sensor variation is an important predictive signal.
6. Temporal validation produces different results from
   leave-one-shipment-out validation.
7. Event-level evaluation requires explicit coverage rules.

## 10. Research limitations

- Only six shipments are available.
- The number of reconstructed risk-level transitions is small.
- Overlapping future prediction windows create dependence
  between positive observations.
- Risk-level transitions are not confirmed physical damage events.
- The strawberry dataset is not pharmaceutical-specific.
- The dataset is not specific to Bengaluru.
- Real weather and routing integration has not yet been
  experimentally validated.
- The simulator is not validated for pharmaceutical stability,
  regulatory compliance, or autonomous release decisions.
- Temporal and LOSO validation estimate different forms
  of generalisation.

## 11. Future work

1. Integrate real weather observations.
2. Integrate route distance and travel-time estimates.
3. Compare fixed-environment and context-aware simulations.
4. Improve temporal generalisation.
5. Evaluate event-level alert burden and warning lead time.
6. Integrate predictive risk outputs with recovery planning.
7. Evaluate autonomous decisions using controlled scenarios.

## 12. Conclusion

ColdChain Guardian establishes an experimental foundation
for combining real sensor-based risk prediction with
simulated autonomous cold-chain decision support.

The results demonstrate useful predictive signals but also
highlight shipment heterogeneity, missed positive observations,
and the limitations of the available dataset.

Further evaluation is required before making claims about
real-world pharmaceutical cold-chain performance.
