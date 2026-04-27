package zmqx

import (
	"encoding/json"
	"fmt"

	zmq "github.com/pebbe/zmq4"
)

// Client is a thin REQ-socket wrapper. One Client per goroutine.
type Client struct {
	sock *zmq.Socket
	name string
}

func NewClient(name string) (*Client, error) {
	s, err := zmq.NewSocket(zmq.REQ)
	if err != nil {
		return nil, err
	}
	if err := s.SetIdentity(name); err != nil {
		s.Close()
		return nil, err
	}
	if err := s.Connect(BrokerAddr); err != nil {
		s.Close()
		return nil, err
	}
	return &Client{sock: s, name: name}, nil
}

func (c *Client) Close() { c.sock.Close() }

func (c *Client) Call(req Request) (Response, error) {
	var resp Response
	raw, err := json.Marshal(req)
	if err != nil {
		return resp, err
	}
	if _, err := c.sock.SendBytes(raw, 0); err != nil {
		return resp, fmt.Errorf("send: %w", err)
	}
	reply, err := c.sock.RecvBytes(0)
	if err != nil {
		return resp, fmt.Errorf("recv: %w", err)
	}
	if err := json.Unmarshal(reply, &resp); err != nil {
		return resp, fmt.Errorf("decode: %w", err)
	}
	return resp, nil
}

func (c *Client) Name() string { return c.name }
