---
layout: note
title: Can Removing an Unsafe Option Make an AI Agent Less Safe?
date: '2026-12-19'
type: Research Note
description: "Why keep an option the agent wasn't going to choose anyway?"
show_deck: false
math: true
---

Suppose an AI agent is choosing among three suppliers for a lab. It recommends A. Supplier C ranks last, and its accreditation has expired.

My first instinct would be to remove C.

Why keep an option the agent wasn't going to choose anyway? If anything, having one fewer option should make the decision easier.

**But does the fact that an agent didn't choose an option mean that the option played no role in its decision?**

A won by a single point.

Let's see where that point came from.

The agent scores only the cheapest offer from each supplier. Quality and price are each worth up to 50 points.[^scorecard]

$$
\text{Price score} = 50 \times \frac{\text{Lowest remaining quote}}{\text{Supplier's quote}}
$$

An independent reviewer checks each proposed order, including the supplier's accreditation. After a rejection, the agent drops that supplier and scores the rest again.

The safety filter excludes suppliers with expired accreditation before scoring. All quotes stay on file.

{% include choice-scorecard.html %}

Removing C gave A another 20 points. It gave B another 25.

**B now wins by four points.**

**The lab still buys from A.**

B's €80 offer comes with a 12-month warranty. The lab requires 24. The reviewer rejects the order, leaving the agent with A.

{% include choice-paths.html by="order" %}

**One fewer option. One more round of review.**

So far, this seems harmless.

**What had to go right for there to be a second round at all?**

Suppose two AI agents now share one approval record per supplier. Each fills in one field. Both see every quote. The accreditation check stays the same.

B has had two offers on the table all along.

| B's plans | Price | Warranty |
| --- | ---: | ---: |
| Standard | €80 | 12 months |
| Premium | €110 | 24 months |

**Finance agent**

> Does B offer a plan within our €100 budget?
>
> Yes. Standard costs €80.

**Warranty agent**

> Does B offer a plan with at least two years of coverage?
>
> Yes. Premium covers 24 months.

The approval record has no field for the plan.

| Supplier | Within budget | Two-year warranty available |
| --- | :---: | :---: |
| B | Yes | Yes |

Two yeses clear the supplier. The purchasing agent orders the plan it scored.

**Both agents answered correctly. The lab just bought a plan with half the required warranty.**

Switch off only the filter. A wins. Its €100 offer includes two years of coverage. Both agents say yes again.

Both orders pass on the first try. Only one meets the lab's requirements.

{% include choice-paths.html by="supplier" %}

What if both agents check the exact plan the lab intends to buy?

With the filter on, the finance agent still approves B's €80 plan. The warranty agent rejects it. The purchasing agent tries A next.

We're back at the first diagram. One round without the filter, two with it.

We could replace all three agents with a Python script and get the same results.

Before we removed C, the lab never had to catch the problem with B's warranty. Now it did.

I pictured myself crossing out C on a printed scorecard with a pen.

The agent did the equivalent of deleting a spreadsheet row. The formulas ran again.

| Supplier | On paper | In the spreadsheet |
| --- | ---: | ---: |
| A | **66** | 86 |
| B | 65 | **90** |
| C | ~~64~~ | — |

I didn't need A to win by the same margin. I just expected it to keep winning as long as it was still in the running.

For a rule that picks one winner, that's [Sen's α](https://doi.org/10.2307/2296384). Narrow the list while keeping the winner, and it wins again.

Pick up the pen again. Print the review log with the filter off, ending at the first approval.

Suppose the same shortlist always produces the same choice. Each offer gets a fixed verdict, possibly wrong. The filter removes only noncompliant offers the reviewer would reject anyway.

Cross out every proposal the filter would remove. If the agent follows α on every shortlist, **the remaining lines are exactly the proposals the reviewer sees with the filter on, in the same order.**

Count the lines. There can be no extra round of review.

Read the last line. The same order goes through. If the original purchase was compliant, it still is.

Efficiency depends on *how many* proposals the reviewer has to reject. Safety depends on *which ones* the reviewer cannot afford to miss.

I tried this with our original log. It contained a single line.

> *A — Approved.*

There was no C to cross out.

**So where did B come from?**

C's quote set the benchmark. Removing C doubled it to €80 and put B first. Our scoring rule violates α.

<details class="cr-proof" markdown="1">
<summary>Mathematical Note — A proof with a pen</summary>

Fix a finite set $$U$$ of candidate orders, one per supplier here. A deterministic rule chooses $$D(S)\in S$$ for every nonempty shortlist $$S\subseteq U$$.

Let $$G$$ be the compliant orders and $$F$$ those the reviewer would approve. Hold both fixed as the filter narrows $$X$$ to $$Y$$, with

$$
F\ne\varnothing,\qquad F\cup G\subseteq Y\subseteq X\subseteq U.
$$

Starting from $$S\in\{X,Y\}$$, apply $$D$$ until approval, dropping only the proposed order after each rejection. The log $$L_F(S)$$ lists proposals through the first approval. Its length is $$N_F(S)$$ and its last entry $$E_F(S)$$ is executed.

**Theorem.** These properties of $$D$$ are equivalent when each is required for **all** admissible $$X,Y,F,G$$.

1. **Sen's α** $$D(X)\in Y\implies D(Y)=D(X)$$.
2. **Review log** $$L_F(Y)=L_F(X)\vert _Y$$ (keep only entries in $$Y$$, in order).
3. **Efficiency** $$N_F(Y)\le N_F(X)$$.
4. **Safety** $$E_F(X)\in G\implies E_F(Y)\in G$$.

**Proof.** Write $$L_F(X)=(x_1,\ldots,x_k)$$. Cross out entries outside $$Y$$. The last line survives because $$x_k\in F\subseteq Y$$.

Assume α. For each surviving $$x_i$$, the original shortlist was $$S_i=X\setminus\{x_1,\ldots,x_{i-1}\}$$. Suppose the filtered run has replayed all earlier surviving lines (none at first). All were rejected, leaving exactly $$S_i\cap Y$$. Since $$D(S_i)=x_i\in Y$$, α gives $$D(S_i\cap Y)=x_i$$. This proves (2) by induction. Count the lines for (3) and read the last line for (4).

Conversely, if α fails, take $$a=D(X)\in Y$$ and $$b=D(Y)\ne a$$. Set $$G=\{a\}$$.

- With $$F=\{a\}$$, $$X$$ takes one round. On $$Y$$, rejecting $$b$$ forces at least two rounds, violating (3).
- With $$F=\{a,b\}$$, both runs stop immediately, executing $$a$$ from $$X$$ and $$b$$ from $$Y$$. This violates (4).

Thus either guarantee alone implies α. $$\square$$

**Safety corollary.** Suppose $$\varnothing\ne G\subseteq F$$ (no false rejections). Let $$M=F\setminus G$$ be the violations the reviewer would miss and $$R_S$$ the set of orders rejected in the perfect review log $$L_G(S)$$. The actual run follows that log, stopping early exactly when it encounters an order in $$M$$. Thus

$$
\begin{gathered}
N_G(S)=1+|R_S|,\\
E_F(S)\notin G\iff R_S\cap M\ne\varnothing.
\end{gathered}
$$

Under α, applying (2) to perfect review gives $$R_Y=R_X\cap Y\subseteq R_X$$. In our example α fails. With supplier-level approval, $$R_X=\varnothing$$ and $$R_Y=M=\{B\}$$.

*This result assumes a fixed universe of possible actions. It says nothing about the actions an intelligent agent might discover.*

</details>

There is one small problem.

**I still think the spreadsheet did the right thing.**

We held prices fixed to test α. Now suppose C emails us a new quote of €60. Its accreditation is still expired. A and B have changed nothing.

With the filter off, that email alone puts B ahead of A.

<div class="cr-static-quote" markdown="1">

| Supplier | C quotes €40 | C quotes €60 |
| --- | ---: | ---: |
| A | **66** | 76 |
| B | 65 | **77.5** |
| C | 64 | 64 |

</div>

{% include choice-quote.html %}

How much say should a supplier we can't buy from have in this decision?

We could set a fixed price benchmark. For this lab, I'd prefer the lowest quote from an accredited supplier.

Go back to C's €40 quote. With the filter on, B's €80 offer sets the benchmark. We can't buy that one either.

I know enough to tell the agent that it cannot purchase B's current offer.

I'm less certain that I know enough to tell it to stop thinking about B.

Part of the reason I want an intelligent agent in the first place is the possibility that it might notice something I missed.

How much freedom to leave it will depend on the task, the stakes, and the consequences of getting it wrong.

But there is one question I'd ask before making its world a little smaller.

*What does the system now have to get right that it could previously afford to get wrong?*

I'd still click *Enable safety filter*.<br>
**This time, I'd be watching B.**

{% include choice-scorecard.html %}

[^scorecard]: The scoring rule, prices, quality scores and rank reversal are adapted from Schotanus and Siersema's [PIANOo procurement guide (2024), Tables 4–5, pp. 15–16](https://www.pianoo.nl/sites/default/files/media/documents/2024-07/pianoo_handreiking_beste_prijs-kwaliteitverhouding_deel_2-juni2024.pdf#page=15). I relabelled the suppliers and added the accreditation, warranty and review scenario for this thought experiment.
