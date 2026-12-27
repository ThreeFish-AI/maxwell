在注明适当出处的前提下，Google 特此授予许可，允许复制本文中的表格和图表，仅用于新闻报道或学术作品。

# Attention Is All You Need

Ashish Vaswani ∗ Google Brain avaswani@google.com

Noam Shazeer ∗ Google Brain noam@google.com

Niki Parmar ∗ Google Research nikip@google.com

Jakob Uszkoreit ∗ Google Research usz@google.com

Llion Jones ∗ Google Research llion@google.com

Aidan N. Gomez ∗† University of Toronto aidan@cs.toronto.edu

Łukasz Kaiser ∗ Google Brain lukaszkaiser@google.com

Illia Polosukhin ∗‡ illia.polosukhin@gmail.com

## 摘要

目前主流的序列转导模型基于复杂的循环或卷积神经网络，包含编码器和解码器。表现最佳的模型还通过注意力机制连接编码器和解码器。我们提出了一种新的简单网络架构——Transformer，完全基于注意力机制，彻底摒弃了循环和卷积。在两个机器翻译任务上的实验表明，这些模型在质量上更优，同时具有更好的并行性，且训练所需时间显著减少。我们的模型在 WMT 2014 英德翻译任务上达到 28.4 BLEU，比已有的最佳结果（包括集成模型）提高了 2 BLEU 以上。在 WMT 2014 英法翻译任务上，我们的模型在 8 块 GPU 上训练 3.5 天后，创造了 41.8 的单模型最先进 BLEU 分数，训练成本仅为文献中最佳模型的一小部分。我们展示了 Transformer 在其他任务上的良好泛化能力，成功将其应用于英语成分句法分析，无论训练数据充足还是有限。

∗ 贡献相同。作者排序随机。Jakob 提出了用自注意力替代 RNN 的设想，并启动了对该想法的评估工作。Ashish 与 Illia 共同设计并实现了最初的 Transformer 模型，并在本工作的各个方面发挥了关键作用。Noam 提出了缩放点积注意力、多头注意力以及无参数位置表示，并成为另一位几乎参与所有细节的成员。Niki 在我们的原始代码库和 tensor2tensor 中设计、实现、调优和评估了无数模型变体。Llion 也尝试了新颖的模型变体，负责我们的初始代码库以及高效推理和可视化。Łukasz 和 Aidan 花费大量时间设计和实现 tensor2tensor 的各个部分，替代了之前的代码库，极大地改善了结果并大幅加速了我们的研究。† 该工作在 Google Brain 完成期间进行。‡ 该工作在 Google Research 完成期间进行。

第 31 届神经信息处理系统大会 (NIPS 2017)，美国加利福尼亚州长滩。

## 1 引言

循环神经网络，尤其是长短期记忆网络 [13] 和门控循环神经网络 [7]，已被确立为序列建模和转导问题（如语言建模和机器翻译）的最先进方法 [35, 2, 5]。此后，大量研究工作继续推进循环语言模型和编码器-解码器架构的边界 [38, 24, 15]。

循环模型通常沿输入和输出序列的符号位置对计算进行分解。将位置与计算时间步对齐后，它们生成一系列隐藏状态 h t，作为前一个隐藏状态 h t − 1 和位置 t 的输入的函数。这种固有的顺序特性使得训练样本内部无法并行化，在序列长度较长时这一问题尤为突出，因为内存限制会阻碍跨样本的批处理。近期研究通过因式分解技巧 [21] 和条件计算 [32] 在计算效率上取得了显著改进，后者还提升了模型性能。然而，顺序计算的根本限制依然存在。

注意力机制已成为各种任务中序列建模和转导模型的重要组成部分，使得模型能够在不考虑输入或输出序列中距离的情况下建模依赖关系 [2, 19]。然而，除了少数例外 [27]，这些注意力机制通常与循环网络结合使用。

在本研究中，我们提出了 Transformer——一种摒弃循环结构、完全依赖注意力机制来建立输入和输出之间全局依赖关系的模型架构。Transformer 支持显著更多的并行化，在 8 块 P100 GPU 上仅需训练 12 小时即可在翻译质量上达到新的最先进水平。

## 2 背景

减少顺序计算的目标同样是 Extended Neural GPU [16]、ByteNet [18] 和 ConvS2S [9] 的基础，这些模型都以卷积神经网络作为基本构建模块，对所有输入和输出位置并行计算隐藏表示。在这些模型中，关联任意两个输入或输出位置信号所需的运算次数随位置间距增长而增加——ConvS2S 为线性增长，ByteNet 为对数增长。这使得学习远距离位置之间的依赖关系更加困难 [12]。在 Transformer 中，这被减少为常数次运算，但代价是由于注意力加权位置的平均化导致的有效分辨率降低，我们通过第 3.2 节中描述的多头注意力来抵消这一影响。

自注意力（self-attention），有时也称为内部注意力（intra-attention），是一种将单个序列中不同位置关联起来以计算序列表示的注意力机制。自注意力已成功应用于多种任务，包括阅读理解、抽象摘要、文本蕴含和学习任务无关的句子表示 [4, 27, 28, 22]。

端到端记忆网络基于循环注意力机制而非序列对齐的循环结构，已被证明在简单语言问答和语言建模任务上表现良好 [34]。

然而，据我们所知，Transformer 是第一个完全依赖自注意力来计算其输入和输出表示，而不使用序列对齐 RNN 或卷积的转导模型。在接下来的章节中，我们将描述 Transformer，阐述自注意力的动机，并讨论其相对于 [17, 18] 和 [9] 等模型的优势。

## 3 模型架构

大多数具有竞争力的神经序列转导模型都采用编码器-解码器结构 [5, 2, 35]。其中，编码器将符号表示的输入序列 (x 1,..., x n) 映射为连续表示的序列 z = (z 1,..., z n)。给定 z，解码器然后逐个元素地生成符号的输出序列 (y 1,..., y m)。在每一步中，模型都是自回归的 [10]，在生成下一个符号时将之前生成的符号作为额外输入。

<img src="assets/fig_p3_1.png" alt="图 1：Transformer 模型架构。" width="295" height="456" style="max-width:100%;height:auto;" />

Transformer 遵循这一整体架构，编码器和解码器均使用堆叠的自注意力和逐位置全连接层，分别如图 1 的左半部分和右半部分所示。

### 3.1 编码器和解码器堆叠

编码器：编码器由 N = 6 个相同层的堆叠组成。每层有两个子层。第一个是多头自注意力机制，第二个是简单的逐位置全连接前馈网络。我们在每个子层周围使用残差连接 [11]，然后进行层归一化 [1]。也就是说，每个子层的输出为 LayerNorm(x + Sublayer(x))，其中 Sublayer(x) 是子层本身实现的函数。为了便于残差连接，模型中所有子层以及嵌入层的输出维度均为 d model = 512。

解码器：解码器同样由 N = 6 个相同层的堆叠组成。除了每个编码器层中的两个子层外，解码器插入了第三个子层，用于对编码器堆叠的输出执行多头注意力。与编码器类似，我们在每个子层周围使用残差连接，然后进行层归一化。我们还修改了解码器堆叠中的自注意力子层，以防止位置关注后续位置。这种掩码操作结合输出嵌入偏移一个位置的事实，确保位置 i 的预测只能依赖于位置小于 i 的已知输出。

### 3.2 注意力

注意力函数可以描述为将一个查询和一组键值对映射到一个输出，其中查询、键、值和输出都是向量。输出计算为值的加权和

<img src="assets/fig_p4_2.png" alt="图 2：（左）缩放点积注意力。（右）多头注意力由多个并行运行的注意力层组成。" width="161" height="223" style="max-width:100%;height:auto;" />

其中，分配给每个值的权重由查询与对应键的兼容性函数计算得出。

#### 3.2.1 缩放点积注意力

我们将这种特定的注意力称为"缩放点积注意力"（图 2）。输入由维度为 d k 的查询和键，以及维度为 d v 的值组成。我们计算查询与所有键的点积，将每个结果除以 √ d k，然后应用 softmax 函数来获得值的权重。

在实践中，我们同时在一组查询上计算注意力函数，这些查询被打包成矩阵 Q。键和值也被打包成矩阵 K 和 V。我们计算输出矩阵如下：

$$
A t t e n t i o n ( Q , K , V ) = s o f t m a x ( \frac { Q K ^ { T } } { \sqrt { d _ { k } } } ) V \quad ( 1 )
$$

两种最常用的注意力函数是加性注意力 [2] 和点积（乘性）注意力。点积注意力与我们的算法相同，只是缺少 1 √ d k 的缩放因子。加性注意力使用具有单个隐藏层的前馈网络来计算兼容性函数。虽然两者在理论复杂度上相似，但点积注意力在实践中更快且更节省空间，因为它可以使用高度优化的矩阵乘法代码来实现。

当 d k 值较小时，两种机制表现相似；但对于较大的 d k 值，不进行缩放的点积注意力不如加性注意力 [3]。我们怀疑对于较大的 d k 值，点积的幅值会变得很大，将 softmax 函数推入梯度极小的区域 4。为了抵消这一影响，我们将点积缩放 1 √ d k。

#### 3.2.2 多头注意力

我们没有使用 d model 维度的键、值和查询执行单一的注意力函数，而是发现将查询、键和值分别用不同的学习线性投影线性投影 h 次到 d k、d k 和 d v 维度是有益的。然后在这些投影版本的查询、键和值上分别并行执行注意力函数，得到 d v 维的

4 为说明为什么点积会变大，假设 q 和 k 的分量是均值为 0、方差为 1 的独立随机变量。那么它们的点积 q · k = P d k i =1 q i k i 的均值为 0，方差为 d k。

输出值。这些输出值被拼接起来并再次进行投影，得到最终的值，如图 2 所示。

多头注意力允许模型联合关注不同位置上来自不同表示子空间的信息。使用单个注意力头时，平均化会抑制这种能力。

$$
\text {MultiHead} ( Q , K , V ) = \text {Concat} ( \text {head} _ { 1 } , \dots , \text {head} _ { \text {h} } ) W ^ { O } \\ \text {where head} _ { \text {i} } = \text {Attention} ( Q W _ { i } ^ { Q } , K W _ { i } ^ { K } , V W _ { i } ^ { V } )
$$

其中投影为参数矩阵 W Q i ∈ R d model × d k, W K i ∈ R d model × d k, W V i ∈ R d model × d v 和 W O ∈ R hd v × d model。

在本工作中，我们使用 h = 8 个并行注意力层（即注意力头）。对于每个头，我们使用 d k = d v = d model /h = 64。由于每个头的维度降低，总计算成本与使用完整维度的单头注意力相似。

#### 3.2.3 注意力在我们模型中的应用

Transformer 以三种不同的方式使用多头注意力：

- 在"编码器-解码器注意力"层中，查询来自前一个解码器层，记忆键和值来自编码器的输出。这使得解码器中的每个位置都能关注输入序列中的所有位置。这模仿了序列到序列模型（如 [38, 2, 9]）中典型的编码器-解码器注意力机制。

- 编码器包含自注意力层。在自注意力层中，所有的键、值和查询来自同一位置——在这里，即编码器前一层的输出。编码器中的每个位置都能关注编码器前一层的所有位置。

- 类似地，解码器中的自注意力层允许解码器中的每个位置关注该位置及之前的所有位置。我们需要阻止解码器中的向左信息流以保持自回归特性。我们在缩放点积注意力中通过将 softmax 输入中对应非法连接的所有值掩码（设为 −∞）来实现这一点。参见图 2。

### 3.3 逐位置前馈网络

除了注意力子层外，我们编码器和解码器中的每一层都包含一个全连接前馈网络，该网络对每个位置分别且相同地应用。它由两个线性变换组成，中间有一个 ReLU 激活函数。

$$
F F N ( x ) = \max ( 0 , x W _ { 1 } + b _ { 1 } ) W _ { 2 } + b _ { 2 } \quad ( 2 )
$$

虽然线性变换在不同位置上是相同的，但它们在不同层之间使用不同的参数。另一种描述方式是将其视为两个核大小为 1 的卷积。输入和输出的维度为 d model = 512，内层的维度为 d ff = 2048。

### 3.4 嵌入与 Softmax

与其他序列转导模型类似，我们使用学习到的嵌入将输入标记和输出标记转换为维度为 d model 的向量。我们还使用通常的学习线性变换和 softmax 函数将解码器输出转换为预测的下一标记概率。在我们的模型中，我们在两个嵌入层和 softmax 前的线性变换之间共享相同的权重矩阵，类似于 [30]。在嵌入层中，我们将这些权重乘以 √ d model。

表 1：不同层类型的最大路径长度、每层复杂度和最少顺序操作数。n 为序列长度，d 为表示维度，k 为卷积核大小，r 为受限自注意力中的邻域大小。

### 3.5 位置编码

由于我们的模型不包含循环和卷积，为了让模型利用序列的顺序信息，我们必须注入关于序列中标记相对或绝对位置的信息。为此，我们在编码器和解码器堆叠底部的输入嵌入中添加了"位置编码"。位置编码与嵌入具有相同的维度 d model，因此两者可以相加。位置编码有多种选择，包括学习得到的和固定的 [9]。

在本工作中，我们使用不同频率的正弦和余弦函数：

$$
P E _ { ( p o s , 2 i ) } = \sin ( p o s / 1 0 0 0 0 ^ { 2 i / d _ { m o d e l } } ) \\ P E _ { ( p o s , 2 i + 1 ) } = \cos ( p o s / 1 0 0 0 0 ^ { 2 i / d _ { m o d e l } } )
$$

其中 pos 是位置，i 是维度。也就是说，位置编码的每个维度对应一个正弦波。波长形成从 2 π 到 10000 · 2 π 的等比数列。我们选择这个函数是因为我们假设它能让模型容易学会通过相对位置进行关注，因为对于任意固定偏移 k，PE pos + k 可以表示为 PE pos 的线性函数。

我们还尝试使用学习得到的位置嵌入 [9]，发现两个版本产生了几乎相同的结果（见表 3 第 (E) 行）。我们选择正弦版本是因为它可能允许模型外推到比训练中遇到的更长的序列长度。

## 4 为什么选择自注意力

在本节中，我们将自注意力层的各个方面与常用于将一个变长符号表示序列 (x 1,..., x n) 映射到另一个等长序列 (z 1,..., z n)（其中 x i, z i ∈ R d）的循环层和卷积层进行比较，例如典型序列转导编码器或解码器中的隐藏层。作为使用自注意力的动机，我们考虑三个需求。

一是每层的总计算复杂度。二是可以并行化的计算量，以所需的最少顺序操作数来衡量。

三是网络中长距离依赖之间的路径长度。学习长距离依赖是许多序列转导任务中的关键挑战。影响学习此类依赖能力的一个关键因素是前向和反向信号在网络中必须遍历的路径长度。输入和输出序列中任意位置组合之间的路径越短，就越容易学习长距离依赖 [12]。因此，我们还比较了由不同层类型组成的网络中任意两个输入和输出位置之间的最大路径长度。

如表 1 所示，自注意力层以常数次顺序执行操作连接所有位置，而循环层需要 O (n) 次顺序操作。在计算复杂度方面，当序列长度 n 小于表示维度 d 时，自注意力层比循环层更快——在机器翻译中最先进模型使用的句子表示（如词片 [38] 和字节对 [31] 表示）中，这通常是成立的。为了提高涉及超长序列任务的计算性能，可以将自注意力限制为仅考虑输入序列中以相应输出位置为中心、大小为 r 的邻域。这会将最大路径长度增加到 O (n/r)。我们计划在未来的工作中进一步研究这种方法。

核宽度 k < n 的单层卷积不能连接所有输入和输出位置对。要做到这一点，在连续核的情况下需要 O (n/k) 个卷积层的堆叠，在空洞卷积 [18] 的情况下需要 O (log k (n)) 个，这增加了网络中任意两个位置之间最长路径的长度。卷积层通常比循环层更昂贵，开销为 k 倍。然而，可分离卷积 [6] 将复杂度大幅降低至 O (k · n · d + n · d 2)。即使 k = n，可分离卷积的复杂度也等于自注意力层和逐位置前馈层的组合，这正是我们在模型中采用的方法。

作为附带的好处，自注意力可能产生更具可解释性的模型。我们检查了模型中的注意力分布，并在附录中展示和讨论了一些示例。不仅各个注意力头明显学会了执行不同的任务，许多注意力头似乎还表现出与句子句法和语义结构相关的行为。

## 5 训练

本节描述我们模型的训练方案。

### 5.1 训练数据与批处理

我们在标准的 WMT 2014 英德数据集上进行训练，该数据集包含约 450 万个句子对。句子使用字节对编码 [3] 进行编码，具有约 37000 个标记的共享源-目标词汇表。对于英法翻译，我们使用了规模更大的 WMT 2014 英法数据集，包含 3600 万个句子，并将标记拆分为 32000 个词片的词汇表 [38]。句子对按近似序列长度进行批量组合。每个训练批次包含一组约 25000 个源标记和 25000 个目标标记的句子对。

### 5.2 硬件与训练计划

我们在一台配备 8 块 NVIDIA P100 GPU 的机器上训练模型。对于我们使用论文中所述超参数的基础模型，每个训练步骤耗时约 0.4 秒。我们总共训练基础模型 100,000 步，即 12 小时。对于我们的大型模型（描述于表 3 底部行），每步耗时 1.0 秒。大型模型训练了 300,000 步（3.5 天）。

### 5.3 优化器

我们使用 Adam 优化器 [20]，参数为 β 1 = 0. 9, β 2 = 0. 98 和 ϵ = 10 − 9。我们在训练过程中根据以下公式调整学习率：

$$
l r a t e = d _ { m o d l } ^ { - 0 . 5 } \cdot \min ( s t e p \_ n u m ^ { - 0 . 5 } , s t e p \_ n u m \cdot w a r m u p \_ s t e p s ^ { - 1 . 5 } ) \quad ( 3 )
$$

这对应于在前 warmup _ steps 个训练步骤中线性增加学习率，之后按步数倒数的平方根成比例地降低。我们使用 warmup _ steps = 4000。

### 5.4 正则化

我们在训练中采用三种类型的正则化：

表 2：Transformer 在英德和英法 newstest2014 测试集上取得了比之前最先进模型更好的 BLEU 分数，且训练成本仅为一小部分。

残差 Dropout 我们在每个子层的输出上应用 dropout [33]，然后将其与子层输入相加并归一化。此外，我们还在编码器和解码器堆叠中的嵌入和位置编码之和上应用 dropout。对于基础模型，我们使用丢弃率 P drop = 0. 1。

标签平滑 在训练期间，我们采用了值为 ϵ ls = 0. 1 的标签平滑 [36]。这会损害困惑度，因为模型学会了更加不确定，但提高了准确率和 BLEU 分数。

## 6 结果

### 6.1 机器翻译

在 WMT 2014 英德翻译任务上，大型 Transformer 模型（表 2 中的 Transformer (big)）比之前报告的最佳模型（包括集成模型）高出 2.0 BLEU 以上，创造了 28.4 的新的最先进 BLEU 分数。该模型的配置列于表 3 底部行。训练在 8 块 P100 GPU 上耗时 3.5 天。即使我们的基础模型也超越了所有先前发表的模型和集成模型，而训练成本仅为任何竞争模型的一小部分。

在 WMT 2014 英法翻译任务上，我们的大型模型取得了 41.0 的 BLEU 分数，超过了所有先前发表的单模型，训练成本不到之前最先进模型的 1/4。用于英法翻译的 Transformer (big) 模型使用了丢弃率 P drop = 0. 1，而非 0. 3。

对于基础模型，我们使用通过对最后 5 个检查点取平均得到的单一模型，这些检查点以 10 分钟间隔保存。对于大型模型，我们对最后 20 个检查点取平均。我们使用束大小为 4 和长度惩罚 α = 0. 6 的束搜索 [38]。这些超参数是在开发集上经过实验后选择的。我们在推理期间将最大输出长度设为输入长度 + 50，但在可能时提前终止 [38]。

表 2 总结了我们的结果，并将我们的翻译质量和训练成本与文献中的其他模型架构进行了比较。我们通过将训练时间、使用的 GPU 数量和每块 GPU 估计的持续单精度浮点运算能力相乘来估算训练模型所用的浮点运算量 5。

### 6.2 模型变体

为了评估 Transformer 不同组件的重要性，我们以不同方式改变了基础模型，测量在

5 我们对 K80、K40、M40 和 P100 分别使用了 2.8、3.7、6.0 和 9.5 TFLOPS 的值。

表 3：Transformer 架构的变体。未列出的值与基础模型相同。所有指标均在英德翻译开发集 newstest2013 上测得。列出的困惑度是按词片的，根据我们的字节对编码，不应与按词的困惑度进行比较。

开发集 newstest2013 上英德翻译性能的变化。我们使用了上一节中描述的束搜索，但没有进行检查点平均。我们在表 3 中展示这些结果。

在表 3 的 (A) 行中，我们在保持计算量不变的情况下改变注意力头的数量以及注意力键和值的维度，如第 3.2.2 节所述。虽然单头注意力比最佳设置差 0.9 BLEU，但过多的注意力头也会导致质量下降。

在表 3 的 (B) 行中，我们观察到减小注意力键大小 d k 会损害模型质量。这表明确定兼容性并不容易，比点积更复杂的兼容性函数可能是有益的。我们进一步在 (C) 和 (D) 行中观察到，正如预期的那样，更大的模型更好，而 dropout 对避免过拟合非常有帮助。在 (E) 行中，我们用学习得到的位置嵌入 [9] 替换了正弦位置编码，并观察到与基础模型几乎相同的结果。

### 6.3 英语成分句法分析

为了评估 Transformer 是否能泛化到其他任务，我们在英语成分句法分析上进行了实验。这项任务面临特定的挑战：输出受到严格的结构约束，且长度显著超过输入。此外，RNN 序列到序列模型在小数据场景下未能取得最先进的结果 [37]。

我们在 Penn Treebank [25] 的华尔街日报 (WSJ) 部分（约 40K 训练句子）上训练了一个 4 层 Transformer，d model = 1024。我们还在半监督设置下进行了训练，使用了更大的高置信度和 BerkleyParser 语料库，约包含 17M 句子 [37]。我们对仅 WSJ 设置使用了 16K 标记的词汇表，对半监督设置使用了 32K 标记的词汇表。

我们仅进行了少量实验来选择 dropout（包括注意力和残差（第 5.4 节））、学习率和束大小，均在 Section 22 开发集上进行选择，所有其他参数与英德基础翻译模型保持不变。在推理期间，我们

表 4：Transformer 在英语成分句法分析上表现出良好的泛化能力（结果在 WSJ 的 Section 23 上）

将最大输出长度增加到输入长度 + 300。我们对仅 WSJ 和半监督设置均使用了束大小 21 和 α = 0. 3。

我们在表 4 中的结果表明，尽管缺乏针对特定任务的调优，我们的模型表现惊人地好，在除循环神经网络语法 [8] 之外的所有先前报告模型中都取得了更好的结果。

与 RNN 序列到序列模型 [37] 不同，即使仅在 WSJ 的 40K 句子训练集上训练，Transformer 也超越了 BerkeleyParser [29]。

## 7 结论

在本工作中，我们提出了 Transformer——第一个完全基于注意力的序列转导模型，用多头自注意力替代了编码器-解码器架构中最常用的循环层。

对于翻译任务，Transformer 的训练速度显著快于基于循环或卷积层的架构。在 WMT 2014 英德和英法翻译任务上，我们都达到了新的最先进水平。在前一个任务中，我们的最佳模型甚至超越了所有先前报告的集成模型。

我们对基于注意力的模型的未来感到兴奋，并计划将其应用于其他任务。我们计划将 Transformer 扩展到涉及文本以外的输入和输出模态的问题，并研究局部受限的注意力机制以高效处理大型输入和输出，如图像、音频和视频。使生成过程更少顺序依赖是我们的另一个研究目标。

我们用于训练和评估模型的代码可在 https://github.com/ tensorflow/tensor2tensor 获取。

致谢 我们感谢 Nal Kalchbrenner 和 Stephan Gouws 提供的富有成果的评论、修正和启发。

## 参考文献

[1] Jimmy Lei Ba, Jamie Ryan Kiros, and Geoffrey E Hinton. Layer normalization. arXiv preprint arXiv:1607.06450, 2016.

[2] Dzmitry Bahdanau, Kyunghyun Cho, and Yoshua Bengio. Neural machine translation by jointly learning to align and translate. CoRR, abs/1409.0473, 2014.

[3] Denny Britz, Anna Goldie, Minh-Thang Luong, and Quoc V. Le. Massive exploration of neural machine translation architectures. CoRR, abs/1703.03906, 2017.

[4] Jianpeng Cheng, Li Dong, and Mirella Lapata. Long short-term memory-networks for machine reading. arXiv preprint arXiv:1601.06733, 2016.

[5] Kyunghyun Cho, Bart van Merrienboer, Caglar Gulcehre, Fethi Bougares, Holger Schwenk, and Yoshua Bengio. Learning phrase representations using rnn encoder-decoder for statistical machine translation. CoRR, abs/1406.1078, 2014.

[6] Francois Chollet. Xception: Deep learning with depthwise separable convolutions. arXiv preprint arXiv:1610.02357, 2016.

[7] Junyoung Chung, Çaglar Gülçehre, Kyunghyun Cho, and Yoshua Bengio. Empirical evaluation of gated recurrent neural networks on sequence modeling. CoRR, abs/1412.3555, 2014.

[8] Chris Dyer, Adhiguna Kuncoro, Miguel Ballesteros, and Noah A. Smith. Recurrent neural network grammars. In Proc. of NAACL, 2016.

[9] Jonas Gehring, Michael Auli, David Grangier, Denis Yarats, and Yann N. Dauphin. Convolu-tional sequence to sequence learning. arXiv preprint arXiv:1705.03122v2, 2017.

[10] Alex Graves. Generating sequences with recurrent neural networks. arXiv preprint arXiv:1308.0850, 2013.

[12] Sepp Hochreiter, Yoshua Bengio, Paolo Frasconi, and Jürgen Schmidhuber. Gradient flow in recurrent nets: the difficulty of learning long-term dependencies, 2001.

[13] Sepp Hochreiter and Jürgen Schmidhuber. Long short-term memory. Neural computation, 9(8):1735–1780, 1997.

[15] Rafal Jozefowicz, Oriol Vinyals, Mike Schuster, Noam Shazeer, and Yonghui Wu. Exploring the limits of language modeling. arXiv preprint arXiv:1602.02410, 2016.

[16] Łukasz Kaiser and Samy Bengio. Can active memory replace attention? In Advances in Neural Information Processing Systems, (NIPS), 2016.

[17] Łukasz Kaiser and Ilya Sutskever. Neural GPUs learn algorithms. In International Conference on Learning Representations (ICLR), 2016.

[18] Nal Kalchbrenner, Lasse Espeholt, Karen Simonyan, Aaron van den Oord, Alex Graves, and Ko-ray Kavukcuoglu. Neural machine translation in linear time. arXiv preprint arXiv:1610.10099v2, 2017.

[19] Yoon Kim, Carl Denton, Luong Hoang, and Alexander M. Rush. Structured attention networks. In International Conference on Learning Representations, 2017.

[20] Diederik Kingma and Jimmy Ba. Adam: A method for stochastic optimization. In ICLR, 2015.

[21] Oleksii Kuchaiev and Boris Ginsburg. Factorization tricks for LSTM networks. arXiv preprint arXiv:1703.10722, 2017.

[22] Zhouhan Lin, Minwei Feng, Cicero Nogueira dos Santos, Mo Yu, Bing Xiang, Bowen Zhou, and Yoshua Bengio. A structured self-attentive sentence embedding. arXiv preprint arXiv:1703.03130, 2017.

[23] Minh-Thang Luong, Quoc V. Le, Ilya Sutskever, Oriol Vinyals, and Lukasz Kaiser. Multi-task sequence to sequence learning. arXiv preprint arXiv:1511.06114, 2015.

[24] Minh-Thang Luong, Hieu Pham, and Christopher D Manning. Effective approaches to attentionbased neural machine translation. arXiv preprint arXiv:1508.04025, 2015.

[25] Mitchell P Marcus, Mary Ann Marcinkiewicz, and Beatrice Santorini. Building a large annotated corpus of english: The penn treebank. Computational linguistics, 19(2):313–330, 1993.

[27] Ankur Parikh, Oscar Täckström, Dipanjan Das, and Jakob Uszkoreit. A decomposable attention model. In Empirical Methods in Natural Language Processing, 2016.

[28] Romain Paulus, Caiming Xiong, and Richard Socher. A deep reinforced model for abstractive summarization. arXiv preprint arXiv:1705.04304, 2017.

[30] Ofir Press and Lior Wolf. Using the output embedding to improve language models. arXiv preprint arXiv:1608.05859, 2016.

[31] Rico Sennrich, Barry Haddow, and Alexandra Birch. Neural machine translation of rare words with subword units. arXiv preprint arXiv:1508.07909, 2015.

[32] Noam Shazeer, Azalia Mirhoseini, Krzysztof Maziarz, Andy Davis, Quoc Le, Geoffrey Hinton, and Jeff Dean. Outrageously large neural networks: The sparsely-gated mixture-of-experts layer. arXiv preprint arXiv:1701.06538, 2017.

[33] Nitish Srivastava, Geoffrey E Hinton, Alex Krizhevsky, Ilya Sutskever, and Ruslan Salakhutdi-nov. Dropout: a simple way to prevent neural networks from overfitting. Journal of Machine Learning Research, 15(1):1929–1958, 2014.

[34] Sainbayar Sukhbaatar, Arthur Szlam, Jason Weston, and Rob Fergus. End-to-end memory networks. In C. Cortes, N. D. Lawrence, D. D. Lee, M. Sugiyama, and R. Garnett, editors, Advances in Neural Information Processing Systems 28, pages 2440–2448. Curran Associates, Inc., 2015.

[35] Ilya Sutskever, Oriol Vinyals, and Quoc VV Le. Sequence to sequence learning with neural networks. In Advances in Neural Information Processing Systems, pages 3104–3112, 2014.

[36] Christian Szegedy, Vincent Vanhoucke, Sergey Ioffe, Jonathon Shlens, and Zbigniew Wojna. Rethinking the inception architecture for computer vision. CoRR, abs/1512.00567, 2015.

[37] Vinyals & Kaiser, Koo, Petrov, Sutskever, and Hinton. Grammar as a foreign language. In Advances in Neural Information Processing Systems, 2015.

[38] Yonghui Wu, Mike Schuster, Zhifeng Chen, Quoc V Le, Mohammad Norouzi, Wolfgang Macherey, Maxim Krikun, Yuan Cao, Qin Gao, Klaus Macherey, et al. Google's neural machine translation system: Bridging the gap between human and machine translation. arXiv preprint arXiv:1609.08144, 2016.

[39] Jie Zhou, Ying Cao, Xuguang Wang, Peng Li, and Wei Xu. Deep recurrent models with fast-forward connections for neural machine translation. CoRR, abs/1606.04199, 2016.

<img src="assets/fig_p13_1.png" alt="图 3：编码器自注意力在第 5 层（共 6 层）中跟踪长距离依赖的注意力机制示例。许多注意力头关注动词 &#x27;making&#x27; 的远距离依赖，完成了短语 &#x27;making...more difficult&#x27;。此处仅展示单词 &#x27;making&#x27; 的注意力。不同颜色代表不同的注意力头。建议彩色查看。" width="528" height="376" style="max-width:100%;height:auto;" />

<img src="assets/fig_p14_1.png" alt="图 4：同样在第 5 层（共 6 层）中，两个显然参与指代消解的注意力头。上：注意力头 5 的完整注意力。下：仅单词 &#x27;its&#x27; 在注意力头 5 和 6 中的隔离注意力。注意该词的注意力非常集中。" width="530" height="696" style="max-width:100%;height:auto;" />

<img src="assets/fig_p15_1.png" alt="图 5：许多注意力头表现出似乎与句子结构相关的行为。我们在上方给出两个这样的例子，来自编码器自注意力第 5 层（共 6 层）的两个不同注意力头。这些注意力头明显学会了执行不同的任务。" width="528" height="661" style="max-width:100%;height:auto;" />

<!— orphan images appended by image_ref_normalizer —>

![图 2：（左）缩放点积注意力。（右）多头注意力由多个并行运行的注意力层组成。](assets/fig_p4_1.png)