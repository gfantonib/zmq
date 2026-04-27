package zmqx

type Request struct {
	Value float64 `json:"value"`
}

type Response struct {
	Prediction float64 `json:"prediction"`
	Model      string  `json:"model"`
	WorkerID   string  `json:"worker_id"`
	LatencyMs  int     `json:"latency_ms"`
}
