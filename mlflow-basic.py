import mlflow

mlflow.set_tracking_uri("http://localhost:5002")
mlflow.set_experiment('my-first-experiment-mlflow')

print("done")