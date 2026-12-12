# Evaluation

| Metric | Value |
| --- | ---: |
| Training rows | 658 |
| Calibration formulations | 86 |
| Holdout formulations | 86 |
| Holdout rows | 158 |
| Train-median baseline MAE | 12.380 MPa |
| Extra Trees MAE | 4.184 MPa |
| Extra Trees RMSE | 5.815 MPa |
| Interval coverage, individual rows | 93.0% |
| Interval coverage, all rows in each formulation | 90.7% |
| Automated Python tests | 8 passed |

The test evaluates one seeded grouped holdout. These results describe this dataset and split. The test suite checks group isolation, fixed-seed model behavior, attribution reconstruction, coverage, schema failures, capacity handling, source citation and irrelevant query behavior.

Startup model fit took 669 ms in the Cloud runtime. Ten warm predictions, including feature contributions and the age curve, had a median of 132.5 ms (86.5–169.4 ms). Peak benchmark process RSS was 136,036 KiB. Public performance is pending deployment.
