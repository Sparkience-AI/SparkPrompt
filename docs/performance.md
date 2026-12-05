# Performance envelope

SparkPrompt accepts at most 200 domain characters, 1,000 skill-description characters, and 8,000 characters each for a learner prompt or generated exercise. Provider calls have 60-second client timeouts, 4,096 output-token caps, and 32,000 response-character caps.

Live exercise generation and optional reference generation each use one provider call,
with one additional attempt per operation if the model returns an invalid format.
Each live attempt uses two sequential calls: one to run the learner's assembled input
and one to coach the learner using the full source pool and target output. Built-in practice uses no provider calls. Release measurements record provider fake-client overhead separately from live-provider latency. No release may claim a live latency guarantee because model, region, quota, and account tier are outside the application boundary. A release is blocked by removal of enforced limits, unbounded retries, or a 2× local fake-client regression without explanation.
