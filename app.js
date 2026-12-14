(function () {
  "use strict";

  var TREATISES = [
    {
      slug: "ill-posedness-spectral-unmixing",
      number: "Treatise I",
      date: "Dec 2026",
      title: "On the Ill-Posedness of Ground-Truth-Free Spectral Unmixing",
      subtitle:
        "Why scalar intensity suppression without multi-objective morphological and downstream phenotyping audits destroys biological fidelity.",
      summary:
        "Analyzes the identifiability failure of unpaired autofluorescence removal in multiplexed immunofluorescence whole-slide images and formulates an audit across spectral rank, compartment geometry, and cellular gating invariants.",
      body: String.raw`
        <p>
          In multiplexed immunofluorescence (mIF) whole-slide imaging, endogenous tissue autofluorescence—arising from lipofuscin granules, cross-linked collagen, elastin fibers, and residual erythrocytes—superimposes broadband emission onto narrowband antibody-conjugated channels. The practical obstacle is foundational: for formalin-fixed, paraffin-embedded clinical tissue, one almost never possesses a paired, autofluorescence-free ground-truth image of the same histological section. Attempts to learn autofluorescence removal in the absence of paired supervision therefore confront an inverse problem that is structurally underdetermined.
        </p>

        <h2>I. Identifiability of the Forward Mixture</h2>
        <p>
          At spatial coordinate $x \in \Omega \subset \mathbb{R}^2$ and spectral channel $\lambda \in \{1, \dots, C\}$, the observed photon count $Y(x, \lambda)$ obeys a linear-plus-background generative process prior to detector saturation:
        </p>

        $$Y(x, \lambda) = \sum_{k=1}^{K} A_{\lambda k}\, s_k(x) + \alpha(x)\, b(\lambda) + \varepsilon(x, \lambda), \qquad s_k(x) \ge 0,\; \alpha(x) \ge 0,$$

        <p>
          where $A \in \mathbb{R}_{\ge 0}^{C \times K}$ denotes the fluorophore mixing matrix, $s_k(x)$ is the true antigen abundance of marker $k$, $b(\lambda)$ is a broadband autofluorescence spectrum, and $\varepsilon$ combines shot and readout noise. When $b(\lambda)$ lies near or within $\operatorname{span}(A)$—the generic case whenever DAPI, FITC, and TRITC bands overlap tissue emission—the nullspace of the forward operator permits exact compensation between true biological signal and endogenous background:
        </p>

        $$\Delta s = -\delta\, A^{\dagger} b \implies A(s + \Delta s) + (\alpha + \delta)\, b = As + \alpha b.$$

        <p>
          Any ground-truth-free estimator must resolve this gauge ambiguity through implicit priors. Yet modern deep learning pipelines routinely replace explicit physical priors with scalar proxy objectives: minimizing inter-channel mutual information, suppressing intensity outside coarse Otsu masks, or maximizing a global foreground-to-background ratio.
        </p>

        <blockquote>
          <p>
            A scalar background-suppression loss cannot distinguish between an autofluorescent elastin sheet and a dimly expressed nuclear transcription factor whose spectral projection aligns with the background subspace.
          </p>
        </blockquote>

        <h2>II. Degenerate Optima Under Scalar Suppression</h2>
        <p>
          Consider a learned unmixing operator $f_\theta : \mathbb{R}^C \to \mathbb{R}^K_{\ge 0}$ trained purely from unpaired tissue cohorts via a scalar intensity penalty $\mathcal{L}_{\text{bg}}(\theta) = \mathbb{E}_{x \in \Omega_{\text{neg}}} \| f_\theta(Y(x)) \|_1$ coupled with a cycle or reconstruction term. Because $\Omega_{\text{neg}}$ is estimated heuristically from morphology or blank-cycle thresholds, two pathologies emerge systematically:
        </p>
        <ol>
          <li>
            <strong>Low-SNR Attenuation Collapse.</strong> Markers with physiologically graded expression—such as PD-L1, FOXP3, or faint axonal neurofilaments—occupy the same intensity decade as mild stromal autofluorescence. Minimizing $\mathcal{L}_{\text{bg}}$ pushes the effective soft-thresholding knee $\tau_k$ above true biological positives, truncating the lower tail of $s_k(x)$ to zero while inflating nominal contrast-to-noise metrics.
          </li>
          <li>
            <strong>Boundary Erosion and Chromatic Bleed.</strong> Where intense lipofuscin aggregates abut genuine cellular membranes, unconstrained spatial-spectral networks achieve zero residual in the background by eroding the adjacent membrane rim, artificially shrinking segmented cell areas and altering nuclear-to-cytoplasmic signal ratios.
          </li>
        </ol>
        <p>
          In both regimes, single-number benchmark scores (background variance reduction, Peak SNR against synthetic blends, or visual cleanliness) report monotonic improvement precisely as biological truth is discarded.
        </p>

        <h2>III. Multi-Objective Invariant Auditing</h2>
        <p>
          If ground truth $s_k^*(x)$ is unobserved, verification cannot rest on cosmetic suppression; it must instead test whether the unmixed field $\hat{s} = f_\theta(Y)$ preserves physical and biological invariants that autofluorescence violates. An unsparing audit requires simultaneous satisfaction across three orthogonal axes:
        </p>

        $$\mathcal{A}(f_\theta) = \Big( \mathcal{E}_{\text{spec}}(\hat{s}),\; \mathcal{E}_{\text{morph}}(\hat{s}),\; \mathcal{E}_{\text{pheno}}(\hat{s}) \Big),$$

        <p>
          whose components probe distinct failure modes:
        </p>
        <ul>
          <li>
            <strong>Spectral Rank &amp; Non-Negativity Conservation.</strong> On pixels containing pure single-antibody control staining, the residual outside the target component must remain statistically indistinguishable from sensor noise $\varepsilon$, bounding over-subtraction $\min_x \hat{s}_k(x) \ge -\eta_\varepsilon$.
          </li>
          <li>
            <strong>Compartmental Morphological Stability.</strong> Nuclear eccentricity, membrane continuity, and perimeter-to-area ratios of canonical structural stains (DAPI, pan-cytokeratin, CD31) computed before and after unmixing must satisfy $\Delta \text{IoU}_{\text{compartment}} \approx 0$ on autofluorescence-free control regions.
          </li>
          <li>
            <strong>Downstream Phenotyping Invariance.</strong> Rather than inspecting raw pixel histograms, one must audit the induced cellular feature manifold: marker co-expression mutual exclusivity (e.g., CD3 vs. pan-cytokeratin), Gaussian-mixture gating thresholds, and Ripley's $K(r)$ spatial clustering across whole slides. Any unmixing transformation that shifts cell-type proportions in clean control tissue is disqualified, regardless of its visual appeal on noisy regions.
          </li>
        </ul>

        <p>
          Ground-truth-free spectral unmixing will remain scientifically suspect so long as it is evaluated by the very scalar contrast metrics it optimizes. Only when intensity removal is subordinated to morphological and phenotyping conservation does an unmixing operator earn the status of a measurement rather than a filter.
        </p>
      `
    },
    {
      slug: "topology-under-sectioning",
      number: "Treatise II",
      date: "Nov 2026",
      title: "Topology Under Sectioning: Auditing Sparse Tubular Segmentation",
      subtitle:
        "Examining patch-wise normalization noise amplification in empty background tiles and 2D sectioning fragmentation of 3D axonal trajectories.",
      summary:
        "Dissects two coupled pathologies in whole-slide neuropathology segmentation: variance blow-up under per-tile normalization at low foreground occupancy, and topological discontinuity induced by microtome slicing.",
      body: String.raw`
        <p>
          Quantitative mapping of peripheral and central innervation in multiplexed immunofluorescence whole-slide images confronts a geometric regime fundamentally distinct from nuclear or glandular segmentation. Annotated neuronal processes—thin, tortuous axons and dendritic arbors—occupy a vanishing fraction of the tissue canvas, frequently with tile-level foreground occupancy $\rho = |\Omega_{\text{fg}}| / |\Omega| < 10^{-3}$. Standard vision architectures ported from dense benchmarks fail silently in this regime because both their preprocessing statistics and their topological assumptions are violated.
        </p>

        <h2>I. Patch-Wise Normalization and the Empty-Tile Singularity</h2>
        <p>
          To accommodate gigapixel whole-slide images in finite GPU memory, inference and training operate over cropped tiles $I_p \in \mathbb{R}^{H \times W}$. A ubiquitous reflex in medical imaging pipelines is per-patch z-score standardization:
        </p>

        $$\tilde{I}_p(x) = \frac{I_p(x) - \mu_p}{\sqrt{\sigma_p^2 + \epsilon}}, \qquad \mu_p = \frac{1}{|p|}\sum_{x \in p} I_p(x),\quad \sigma_p^2 = \frac{1}{|p|}\sum_{x \in p}\bigl(I_p(x) - \mu_p\bigr)^2.$$

        <p>
          While harmless when every patch contains both background and target structures, patch-wise normalization exhibits a severe scale singularity under sparsity. Partition tiles into foreground-bearing ($\rho_p > 0$) and empty background ($\rho_p = 0$). On a foreground-bearing tile with sparse neurites of peak intensity $A_{\text{sig}}$ over background variance $\sigma_{\text{bg}}^2$, the total variance is $\sigma_p^2 \approx \sigma_{\text{bg}}^2 + \rho_p(1-\rho_p) A_{\text{sig}}^2$. On an empty tile, $\sigma_p^2 = \sigma_{\text{bg}}^2 \ll A_{\text{sig}}^2$.
        </p>
        <p>
          Consequently, dividing by $\sigma_p$ rescales pure thermal noise, weak collagen autofluorescence, and dust artifacts in empty tiles to unit standard deviation:
        </p>

        $$\operatorname{Var}\!\bigl(\tilde{I}_p \,\big|\, \rho_p = 0\bigr) = 1 \quad \text{while} \quad \max_{x \in p} \tilde{I}_p(x)\big|_{\rho_p = 0} \sim \mathcal{O}\!\left(\sqrt{2 \ln(HW)}\right) \approx 3.5\text{--}4.2.$$

        <p>
          When a convolutional encoder receives an empty tile whose stochastic fluctuations have been rescaled to the exact dynamic range of true axonal filaments, spurious ridge responses are systematically hallucinated. Worse still, patch-level Dice loss computed over sparse batches produces unstable gradients unless normalization is anchored to slide-level or tissue-quantile physical statistics rather than local crop variance.
        </p>

        <blockquote>
          <p>
            Normalizing each tile independently erases the physical meaning of photon count; in sparse tubular imaging, an empty patch is not a neutral baseline—it is a variance amplifier.
          </p>
        </blockquote>

        <h2>II. Microtome Sectioning and 2D Topological Fragmentation</h2>
        <p>
          The second failure mode is physical rather than statistical. An axonal arbor in situ is a connected one-dimensional manifold embedded in three dimensions, $\gamma : [0, L] \to \mathbb{R}^3$. Histological preparation slices this volume with a microtome into thin optical slabs $S = \mathbb{R}^2 \times [z_0, z_0 + \Delta z]$, where $\Delta z \approx 4\text{--}5\,\mu\text{m}$. The observable object on the slide is the intersection set:
        </p>

        $$\Gamma_{2\text{D}} = \pi_{xy}\!\bigl(\gamma([0, L]) \cap S\bigr).$$

        <p>
          Whenever the axon's tangent vector $\dot{\gamma}(t) = (\dot{x}, \dot{y}, \dot{z})$ passes obliquely through the upper or lower boundary planes $z = z_0$ and $z = z_0 + \Delta z$, a single continuous 3D fiber is shattered into disjoint 2D chord fragments and punctate cross-sections. Denoting by $\beta_0$ the zero-th Betti number (connected component count), a single biological trajectory of $\beta_0(\gamma) = 1$ routinely manifests in the focal plane as $\beta_0(\Gamma_{2\text{D}}) \gg 1$.
        </p>
        <p>
          This physical projection creates an immediate paradox for topology-preserving loss functions such as centerline Dice (clDice) or persistent-homology $\beta_0$ penalties:
        </p>
        <ol>
          <li>
            Enforcing global connectedness across a 2D tile forces the network to bridge physically absent out-of-plane excursions, fabricating false axons across intervening stroma.
          </li>
          <li>
            Conversely, purely pixel-wise binary cross-entropy treats a 1-pixel break along an in-plane fiber identically to an oblique section exit, penalizing neither topological fractures nor directional incoherence.
          </li>
        </ol>

        <h2>III. Orientation Fields Without Polarity Artifacts</h2>
        <p>
          What remains invariant under thin sectioning is not global 2D connectivity, but <em>local axial alignment</em>: every preserved chord fragment carries a well-defined tangent axis $\pm \mathbf{n}(x) \in \mathbb{RP}^1$ that is invariant under orientation reversal ($\mathbf{n} \sim -\mathbf{n}$). Representing curvilinear structure via an unconstrained vector field suffers from an artificial $\pi$-phase singularity whenever a curve reverses traversal convention.
        </p>
        <p>
          Passing to the traceless nematic $Q$-tensor representation resolves this gauge defect cleanly in $d = 2$ dimensions:
        </p>

        $$Q(x) = s(x)\left(\mathbf{n}(x)\otimes \mathbf{n}(x) - \frac{1}{2}I_2\right) = \frac{s(x)}{2} \begin{pmatrix} \cos 2\theta(x) & \sin 2\theta(x) \\ \sin 2\theta(x) & -\cos 2\theta(x) \end{pmatrix},$$

        <p>
          where $s(x) \in [0, 1]$ encodes local scalar tubular order and $\theta(x) \in [0, \pi)$ is the tangent orientation modulo $\pi$. Because $Q(\theta + \pi) = Q(\theta)$, the representation is smooth everywhere along non-branching segments, vanishes identically in isotropic background regions ($s(x) \to 0$), and decouples local geometric coherence from arbitrary global intensity normalization.
        </p>
        <p>
          Auditing sparse tubular segmentation therefore requires abandoning naive patch normalization and global 2D connectedness assumptions in favor of slide-calibrated intensity scales, topological metrics conditioned on sectioning geometry, and antipodal-invariant orientation fields.
        </p>
      `
    }
  ];

  var ARCHIVE = [
    {
      year: "2026",
      title:
        "Physics-Guided Neuron Segmentation in Multiplexed Immunofluorescence via Nematic Q-Tensor Representation",
      venue: "Manuscript, 2026",
      authors: "Zixuan Liang et al.",
      note:
        "Introduces a traceless nematic order tensor formulation and slide-calibrated intensity invariance for sparse, anisotropic axonal segmentation in whole-slide mIF pathology."
    },
    {
      year: "2024",
      title:
        "A Dual-Branch Self-Supervised Learning Framework for Histopathology Representation",
      venue: "IEEE International Conference on Bioinformatics and Biomedicine (IEEE BIBM), 2024",
      authors: "Zixuan Liang et al.",
      note:
        "Proposes a dual-branch self-supervised objective decoupling local cellular morphology from global tissue architecture for label-efficient computational pathology."
    }
  ];

  var appEl = document.getElementById("app");
  var navLinks = document.querySelectorAll(".nav-link");

  function renderMath(container) {
    if (typeof window.renderMathInElement === "function") {
      window.renderMathInElement(container, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "$", right: "$", display: false }
        ],
        throwOnError: false,
        strict: false
      });
    }
  }

  function setActiveNav(routeName) {
    for (var i = 0; i < navLinks.length; i++) {
      var link = navLinks[i];
      var target = link.getAttribute("data-nav");
      if (target === routeName) {
        link.classList.add("is-active");
        link.setAttribute("aria-current", "page");
      } else {
        link.classList.remove("is-active");
        link.removeAttribute("aria-current");
      }
    }
  }

  function buildTreatiseListHTML(includeSummaries) {
    return TREATISES.map(function (t) {
      var summaryHTML = includeSummaries
        ? '<p class="ledger-summary">' + t.summary + "</p>"
        : "";
      return (
        '<li class="ledger-item">' +
        '  <div class="ledger-row">' +
        '    <a href="#/treatise/' +
        t.slug +
        '" class="ledger-title-link">' +
        t.title +
        "</a>" +
        '    <span class="ledger-meta">' +
        t.date +
        "</span>" +
        "  </div>" +
        summaryHTML +
        "</li>"
      );
    }).join("");
  }

  function buildArchiveListHTML(includeNotes) {
    return ARCHIVE.map(function (entry) {
      var noteHTML = includeNotes
        ? '<p class="archive-abstract">' + entry.note + "</p>"
        : "";
      return (
        '<li class="ledger-item">' +
        '  <div class="ledger-row">' +
        '    <span class="ledger-title-static">' +
        entry.title +
        "</span>" +
        '    <span class="ledger-meta">' +
        entry.year +
        "</span>" +
        "  </div>" +
        '  <p class="ledger-venue">' +
        entry.venue +
        "</p>" +
        noteHTML +
        "</li>"
      );
    }).join("");
  }

  function renderManifesto() {
    document.title = "Zixuan Liang — Treatises & Working Notes";
    setActiveNav("manifesto");

    appEl.innerHTML =
      '<blockquote class="epigraph">' +
      "  <p>“Biological systems do not yield to benchmarks optimized in a vacuum; they yield only to physical invariants and unsparing verification.”</p>" +
      "</blockquote>" +
      '<section class="manifesto-prose" aria-label="Research manifesto">' +
      "  <p>This site serves as a permanent ledger of research notes, formal derivations, and methodological critiques across computational pathology, statistical inference, and biological representation learning. Rather than cataloging incremental benchmark gains, these entries examine where learning-based estimators violate the physical, optical, and geometric laws of the specimens they purport to measure.</p>" +
      "  <p>Current inquiries focus on two recurring failure modes in quantitative tissue imaging: the identifiability and auditability of ground-truth-free autofluorescence removal in multiplexed immunofluorescence (mIF) whole-slide images, and the coupled pathologies of variance amplification and topological distortion in sparse, elongated neuron segmentation under thin histological sectioning.</p>" +
      "</section>" +
      '<section class="ledger-section" aria-labelledby="heading-treatises">' +
      '  <h2 id="heading-treatises" class="section-heading">Section I — Treatises &amp; Working Notes</h2>' +
      '  <ul class="ledger-list">' +
      buildTreatiseListHTML(true) +
      "  </ul>" +
      "</section>" +
      '<section class="ledger-section" aria-labelledby="heading-archive">' +
      '  <h2 id="heading-archive" class="section-heading">Section II — Formal Archive</h2>' +
      '  <ul class="ledger-list">' +
      buildArchiveListHTML(false) +
      "  </ul>" +
      "</section>";

    renderMath(appEl);
  }

  function renderTreatisesIndex() {
    document.title = "Treatises & Working Notes — Zixuan Liang";
    setActiveNav("treatises");

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Section I — Treatises &amp; Working Notes</h1>' +
      '  <p class="page-lead">Long-form technical notes interrogating measurement validity, statistical identifiability, and geometric invariants in computational pathology.</p>' +
      "</header>" +
      '<ul class="ledger-list">' +
      buildTreatiseListHTML(true) +
      "</ul>";

    renderMath(appEl);
  }

  function renderTreatise(slug) {
    var treatise = null;
    for (var i = 0; i < TREATISES.length; i++) {
      if (TREATISES[i].slug === slug) {
        treatise = TREATISES[i];
        break;
      }
    }

    if (!treatise) {
      renderNotFound();
      return;
    }

    document.title = treatise.title + " — Zixuan Liang";
    setActiveNav("treatises");

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      "<article>" +
      '  <header class="treatise-header">' +
      '    <p class="treatise-kicker">' +
      treatise.number +
      " &middot; " +
      treatise.date +
      "</p>" +
      '    <h1 class="treatise-title">' +
      treatise.title +
      "</h1>" +
      '    <p class="treatise-subtitle">' +
      treatise.subtitle +
      "</p>" +
      '    <div class="treatise-byline">Zixuan Liang</div>' +
      "  </header>" +
      '  <div class="treatise-body">' +
      treatise.body +
      "  </div>" +
      '  <footer class="treatise-endmatter">' +
      '    <a href="#/" class="return-link" style="margin-bottom:0;">&larr; Return to index</a>' +
      '    <span class="treatise-stamp">Filed ' +
      treatise.date +
      "</span>" +
      "  </footer>" +
      "</article>";

    renderMath(appEl);
  }

  function renderArchive() {
    document.title = "Formal Archive — Zixuan Liang";
    setActiveNav("archive");

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Section II — Formal Archive</h1>' +
      '  <p class="page-lead">Chronological ledger of formal manuscripts and peer-reviewed publications.</p>' +
      "</header>" +
      '<ul class="ledger-list">' +
      buildArchiveListHTML(true) +
      "</ul>";

    renderMath(appEl);
  }

  function renderNotFound() {
    document.title = "Entry Not Found — Zixuan Liang";
    setActiveNav("");

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Entry Not Found</h1>' +
      '  <p class="page-lead">The requested treatise or archive record does not exist in this ledger.</p>' +
      "</header>";
  }

  function parseRoute() {
    var rawHash = window.location.hash || "#/";
    var path = rawHash.replace(/^#/, "");
    if (!path || path === "/") {
      return { view: "manifesto" };
    }
    var normalized = path.replace(/\/+$/, "");
    if (normalized === "/treatises") {
      return { view: "treatises" };
    }
    if (normalized === "/archive") {
      return { view: "archive" };
    }
    if (normalized.indexOf("/treatise/") === 0) {
      var slug = normalized.slice("/treatise/".length);
      return { view: "treatise", slug: decodeURIComponent(slug) };
    }
    return { view: "not_found" };
  }

  function dispatchRoute() {
    var route = parseRoute();
    if (route.view === "manifesto") {
      renderManifesto();
    } else if (route.view === "treatises") {
      renderTreatisesIndex();
    } else if (route.view === "treatise") {
      renderTreatise(route.slug);
    } else if (route.view === "archive") {
      renderArchive();
    } else {
      renderNotFound();
    }
    window.scrollTo(0, 0);
  }

  window.addEventListener("hashchange", dispatchRoute);

  function boot() {
    if (!window.location.hash) {
      if (window.history && window.history.replaceState) {
        window.history.replaceState(null, "", "#/");
      } else {
        window.location.hash = "#/";
      }
    }
    dispatchRoute();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }

  // Ensure deferred KaTeX renders even if script load order varies on slow networks
  window.addEventListener("load", function () {
    renderMath(appEl);
  });
})();
