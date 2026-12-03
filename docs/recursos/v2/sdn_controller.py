#!/usr/bin/env python3

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, ipv4

class OVSContainerIsolator(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # 1. Regra padrão (Priority 0): Comportamento Normal L2
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_NORMAL)]
        self.add_flow(datapath, priority=0, match=match, actions=actions)

        # 2. Aplicar regras de isolamento específicas
        self.apply_isolation_rules(datapath)

    def add_flow(self, datapath, priority, match, actions):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        mod = parser.OFPFlowMod(
            datapath=datapath,
            priority=priority,
            match=match,
            instructions=inst
        )
        datapath.send_msg(mod)

    def apply_isolation_rules(self, datapath):
        parser = datapath.ofproto_parser
        
        # IPs dos containers da sua arquitetura
        ip_ubuntu1 = "192.168.10.105"
        ip_ubuntu2 = "192.168.10.106"
        ip_ubuntu3 = "192.168.10.107"

        # --- ISOLAMENTO: Bloqueia tráfego bidirecional ubuntu1 <-> ubuntu2 ---
        
        # ubuntu1 -> ubuntu2 (DROP)
        match1 = parser.OFPMatch(eth_type=0x0800, ipv4_src=ip_ubuntu1, ipv4_dst=ip_ubuntu2)
        self.add_flow(datapath, priority=100, match=match1, actions=[])

        # ubuntu2 -> ubuntu1 (DROP)
        match2 = parser.OFPMatch(eth_type=0x0800, ipv4_src=ip_ubuntu2, ipv4_dst=ip_ubuntu1)
        self.add_flow(datapath, priority=100, match=match2, actions=[])

        # --- ISOLAMENTO: Bloqueia ubuntu3 de alcançar ubuntu1 e ubuntu2 ---
        
        match3 = parser.OFPMatch(eth_type=0x0800, ipv4_src=ip_ubuntu3, ipv4_dst=ip_ubuntu1)
        self.add_flow(datapath, priority=100, match=match3, actions=[])

        match4 = parser.OFPMatch(eth_type=0x0800, ipv4_src=ip_ubuntu3, ipv4_dst=ip_ubuntu2)
        self.add_flow(datapath, priority=100, match=match4, actions=[])

        print("[SDN Controller] Regras de isolamento OpenFlow instaladas com sucesso!")
