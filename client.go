package main

import (
	"fmt"
	"log"
	"math/rand"
	"sync"

	"zmq-study/internal/zmqx"
)

func runClient(name string, wg *sync.WaitGroup) {
	defer wg.Done()

	c, err := zmqx.NewClient(name)
	if err != nil {
		log.Printf("[%s] connect: %v", name, err)
		return
	}
	defer c.Close()

	for i := range zmqx.ReqsPerClient {
		val := zmqx.MinRequestValue + rand.Float64()*(zmqx.MaxRequestValue-zmqx.MinRequestValue)
		resp, err := c.Call(zmqx.Request{Value: val})
		if err != nil {
			log.Printf("[%s] call %d: %v", name, i, err)
			return
		}
		fmt.Printf("[%s] #%d value=%.3f -> pred=%.3f model=%s worker=%s latency=%dms\n",
			name, i, val, resp.Prediction, resp.Model, resp.WorkerID, resp.LatencyMs)
	}
}

func main() {
	var wg sync.WaitGroup
	for i := range zmqx.NumClients {
		wg.Add(1)
		go runClient(fmt.Sprintf("client-%d", i), &wg)
	}
	wg.Wait()
	fmt.Println("all clients done")
}
