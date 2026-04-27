package zmqx

// Shared knobs for the Go client side.
const (
	BrokerAddr      = "tcp://127.0.0.1:5555"
	NumClients      = 3
	ReqsPerClient   = 5
	MinRequestValue = 0.1
	MaxRequestValue = 9.9
)
