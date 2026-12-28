Anthropic Labs 的 Prithvi Rajasekaran 研究怎样让 Claude 连续几小时独立做出能用的应用，难点之一是 Agent 给自己打分总偏高。作者的办法是分成三个 Agent：扩写需求的 planner、写代码的 generator 和专门挑毛病的 evaluator，后者用浏览器自动化工具 Playwright 像用户一样实际点击应用。

让 Opus 4.5 开发一个复古游戏制作工具时，单个 Agent 花 20 分钟、9 美元，做出的游戏对操作毫无反应；三 Agent 版本花 6 小时、200 美元，游戏能玩了。换成 Opus 4.6 后，分批开发（sprint）的环节可以删掉，evaluator 只在任务超出模型单独能做好的范围时才划算，所以每次换新模型都该重新检查哪些部件还需要。作者承认调过几轮的 evaluator 仍会漏掉深层功能里的 Bug。
