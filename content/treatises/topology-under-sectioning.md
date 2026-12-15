---
slug: topology-under-sectioning
series: TECH
code: TECH-002
number: Treatise II · TECH-002
date: Nov 2026
order: 2
title: "Topology Under Sectioning: Auditing Sparse Tubular Segmentation"
subtitle: Examining patch-wise normalization noise amplification in empty background tiles and 2D sectioning fragmentation of 3D axonal trajectories.
summary: Dissects two coupled pathologies in whole-slide neuropathology segmentation: variance blow-up under per-tile normalization at low foreground occupancy, and topological discontinuity induced by microtome slicing.
---

Quantitative mapping of peripheral and central innervation in multiplexed immunofluorescence whole-slide images confronts a geometric regime fundamentally distinct from nuclear or glandular segmentation. Annotated neuronal processes—thin, tortuous axons and dendritic arbors—occupy a vanishing fraction of the tissue canvas, frequently with tile-level foreground occupancy $\rho = |\Omega_{\text{fg}}| / |\Omega| < 10^{-3}$. Standard vision architectures ported from dense benchmarks fail silently in this regime because both their preprocessing statistics and their topological assumptions are violated.

## I. Patch-Wise Normalization and the Empty-Tile Singularity

To accommodate gigapixel whole-slide images in finite GPU memory, inference and training operate over cropped tiles $I_p \in \mathbb{R}^{H \times W}$. A ubiquitous reflex in medical imaging pipelines is per-patch z-score standardization:

$$\tilde{I}_p(x) = \frac{I_p(x) - \mu_p}{\sqrt{\sigma_p^2 + \epsilon}}, \qquad \mu_p = \frac{1}{|p|}\sum_{x \in p} I_p(x),\quad \sigma_p^2 = \frac{1}{|p|}\sum_{x \in p}\bigl(I_p(x) - \mu_p\bigr)^2.$$

While harmless when every patch contains both background and target structures, patch-wise normalization exhibits a severe scale singularity under sparsity. Partition tiles into foreground-bearing ($\rho_p > 0$) and empty background ($\rho_p = 0$). On a foreground-bearing tile with sparse neurites of peak intensity $A_{\text{sig}}$ over background variance $\sigma_{\text{bg}}^2$, the total variance is $\sigma_p^2 \approx \sigma_{\text{bg}}^2 + \rho_p(1-\rho_p) A_{\text{sig}}^2$. On an empty tile, $\sigma_p^2 = \sigma_{\text{bg}}^2 \ll A_{\text{sig}}^2$.

Consequently, dividing by $\sigma_p$ rescales pure thermal noise, weak collagen autofluorescence, and dust artifacts in empty tiles to unit standard deviation:

$$\operatorname{Var}\!\bigl(\tilde{I}_p \,\big|\, \rho_p = 0\bigr) = 1 \quad \text{while} \quad \max_{x \in p} \tilde{I}_p(x)\big|_{\rho_p = 0} \sim \mathcal{O}\!\left(\sqrt{2 \ln(HW)}\right) \approx 3.5\text{--}4.2.$$

When a convolutional encoder receives an empty tile whose stochastic fluctuations have been rescaled to the exact dynamic range of true axonal filaments, spurious ridge responses are systematically hallucinated. Worse still, patch-level Dice loss computed over sparse batches produces unstable gradients unless normalization is anchored to slide-level or tissue-quantile physical statistics rather than local crop variance.

> Normalizing each tile independently erases the physical meaning of photon count; in sparse tubular imaging, an empty patch is not a neutral baseline—it is a variance amplifier.

## II. Microtome Sectioning and 2D Topological Fragmentation

The second failure mode is physical rather than statistical. An axonal arbor in situ is a connected one-dimensional manifold embedded in three dimensions, $\gamma : [0, L] \to \mathbb{R}^3$. Histological preparation slices this volume with a microtome into thin optical slabs $S = \mathbb{R}^2 \times [z_0, z_0 + \Delta z]$, where $\Delta z \approx 4\text{--}5\,\mu\text{m}$. The observable object on the slide is the intersection set:

$$\Gamma_{2\text{D}} = \pi_{xy}\!\bigl(\gamma([0, L]) \cap S\bigr).$$

Whenever the axon's tangent vector $\dot{\gamma}(t) = (\dot{x}, \dot{y}, \dot{z})$ passes obliquely through the upper or lower boundary planes $z = z_0$ and $z = z_0 + \Delta z$, a single continuous 3D fiber is shattered into disjoint 2D chord fragments and punctate cross-sections. Denoting by $\beta_0$ the zero-th Betti number (connected component count), a single biological trajectory of $\beta_0(\gamma) = 1$ routinely manifests in the focal plane as $\beta_0(\Gamma_{2\text{D}}) \gg 1$.

This physical projection creates an immediate paradox for topology-preserving loss functions such as centerline Dice (clDice) or persistent-homology $\beta_0$ penalties:

1. Enforcing global connectedness across a 2D tile forces the network to bridge physically absent out-of-plane excursions, fabricating false axons across intervening stroma.
2. Conversely, purely pixel-wise binary cross-entropy treats a 1-pixel break along an in-plane fiber identically to an oblique section exit, penalizing neither topological fractures nor directional incoherence.

## III. Orientation Fields Without Polarity Artifacts

What remains invariant under thin sectioning is not global 2D connectivity, but *local axial alignment*: every preserved chord fragment carries a well-defined tangent axis $\pm \mathbf{n}(x) \in \mathbb{RP}^1$ that is invariant under orientation reversal ($\mathbf{n} \sim -\mathbf{n}$). Representing curvilinear structure via an unconstrained vector field suffers from an artificial $\pi$-phase singularity whenever a curve reverses traversal convention.

Passing to the traceless nematic $Q$-tensor representation resolves this gauge defect cleanly in $d = 2$ dimensions:

$$Q(x) = s(x)\left(\mathbf{n}(x)\otimes \mathbf{n}(x) - \frac{1}{2}I_2\right) = \frac{s(x)}{2} \begin{pmatrix} \cos 2\theta(x) & \sin 2\theta(x) \\ \sin 2\theta(x) & -\cos 2\theta(x) \end{pmatrix},$$

where $s(x) \in [0, 1]$ encodes local scalar tubular order and $\theta(x) \in [0, \pi)$ is the tangent orientation modulo $\pi$. Because $Q(\theta + \pi) = Q(\theta)$, the representation is smooth everywhere along non-branching segments, vanishes identically in isotropic background regions ($s(x) \to 0$), and decouples local geometric coherence from arbitrary global intensity normalization.

Auditing sparse tubular segmentation therefore requires abandoning naive patch normalization and global 2D connectedness assumptions in favor of slide-calibrated intensity scales, topological metrics conditioned on sectioning geometry, and antipodal-invariant orientation fields.
