#!/bin/sh

sudo ovs-vsctl show
sudo ovs-vsctl set bridge br0 protocols=OpenFlow13
sudo ovs-vsctl set-controller br0 tcp:127.0.0.1:6653

