"""模型层：单一 OpenAI-compatible ModelGateway 及其协议能力。

业务层只经本包的 gateway 调用模型，不 import 任何厂商 SDK。
错误码 / 退避 / 熔断 / 审计 / 容错解析分别落在独立模块，逐项可测。
"""
