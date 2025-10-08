// Team data organized by league for BOTH prediction and historical
const LEAGUE_TEAMS = {
  premier_league: [
    'Arsenal', 'Aston Villa', 'Bournemouth', 'Brentford', 'Brighton and Hove Albion',
    'Burnley', 'Chelsea', 'Crystal Palace', 'Everton', 'Fulham', 'Ipswich Town',
    'Leeds United', 'Leicester City', 'Liverpool', 'Manchester City', 
    'Manchester United', 'Newcastle United', 'Nottingham Forest', 'Sunderland',
    'Tottenham Hotspur', 'West Ham United', 'Wolverhampton Wanderers'
  ].sort(),
  
  la_liga: [
    'Alaves', 'Atletico Madrid', 'Athletic Bilbao', 'Barcelona', 'Real Betis',
    'Celta Vigo', 'Elche', 'Espanyol', 'Getafe', 'Girona', 'Levante',
    'Mallorca', 'Osasuna', 'Oviedo', 'Rayo Vallecano', 'Real Madrid',
    'Real Sociedad', 'Sevilla', 'Valencia', 'Villarreal'
  ].sort(),
  
  serie_a: [
    'Atalanta', 'Bologna', 'Cagliari', 'Como', 'Cremonese', 'Fiorentina',
    'Genoa', 'Hellas Verona', 'Inter Milan', 'Juventus', 'Lazio', 'Lecce',
    'Milan', 'Napoli', 'Parma', 'Pisa', 'Roma', 'Sassuolo', 'Torino', 'Udinese'
  ].sort(),
  
  bundesliga: [
    'Augsburg', 'Bayern Munich', 'Bayer Leverkusen', 'Dortmund', 
    'Eintracht Frankfurt', 'Freiburg', 'Hamburger SV', 'Heidenheim', 'Hoffenheim',
    'Koln', 'Mainz 05', 'Monchengladbach', 'RB Leipzig', 'St Pauli', 'Stuttgart',
    'Union Berlin', 'Werder Bremen', 'Wolfsburg'
  ].sort(),
  
  ligue_1: [
    'Angers', 'Auxerre', 'Brest', 'Le Havre', 'Lens', 'Lille', 'Lorient',
    'Lyon', 'Marseille', 'Metz', 'Monaco', 'Nantes', 'Nice', 'Paris FC',
    'Paris Saint-Germain', 'Rennes', 'Strasbourg', 'Toulouse'
  ].sort()
};

document.addEventListener("DOMContentLoaded", () => {
  console.log("[BIG5] DOM loaded, initializing Big 5 Leagues predictor");

  // Get all DOM elements
  const predictionForm = document.getElementById("predictionForm");
  const historicalForm = document.getElementById("historicalForm");
  const predictBtn = document.getElementById("predictBtn");
  const historicalBtn = document.getElementById("historicalBtn");
  const resultsContainer = document.getElementById("results");
  const historicalResultsContainer = document.getElementById("historicalResults");
  const errorContainer = document.getElementById("error");
  
  const predictionPanel = document.getElementById("predictionPanel");
  const historicalPanel = document.getElementById("historicalPanel");
  
  const navLinks = document.querySelectorAll(".nav-link");
  
  // Prediction dropdown elements
  const predLeagueSelect = document.getElementById("predLeagueSelect");
  const predHomeTeamSelect = document.getElementById("homeTeam");
  const predAwayTeamSelect = document.getElementById("awayTeam");
  
  // Historical dropdown elements
  const histLeagueSelect = document.getElementById("histLeagueSelect");
  const histHomeTeamSelect = document.getElementById("histHomeTeam");
  const histAwayTeamSelect = document.getElementById("histAwayTeam");

  console.log("[BIG5] Elements initialized");

  // Navigation between predictor and historical views
  navLinks.forEach(link => {
    link.addEventListener("click", () => {
      const view = link.getAttribute("data-view");
      
      // Update active state
      navLinks.forEach(l => l.classList.remove("active"));
      link.classList.add("active");
      
      // Hide all results
      hideResults();
      hideHistoricalResults();
      hideError();
      
      // Show appropriate panel
      if (view === "predictor") {
        predictionPanel.style.display = "block";
        historicalPanel.style.display = "none";
      } else if (view === "historical") {
        predictionPanel.style.display = "none";
        historicalPanel.style.display = "block";
      }
    });
  });

  // PREDICTION league selection handler
  if (predLeagueSelect) {
    predLeagueSelect.addEventListener("change", (e) => {
      const selectedLeague = e.target.value;
      console.log("[BIG5] Prediction league selected:", selectedLeague);

      if (!selectedLeague) {
        predHomeTeamSelect.disabled = true;
        predAwayTeamSelect.disabled = true;
        predHomeTeamSelect.innerHTML = '<option value="">Select league first...</option>';
        predAwayTeamSelect.innerHTML = '<option value="">Select league first...</option>';
        return;
      }

      const teams = LEAGUE_TEAMS[selectedLeague] || [];
      
      // Populate home team select
      predHomeTeamSelect.innerHTML = '<option value="">Select home team...</option>';
      teams.forEach(team => {
        const option = document.createElement("option");
        option.value = team;
        option.textContent = team;
        predHomeTeamSelect.appendChild(option);
      });
      predHomeTeamSelect.disabled = false;

      // Populate away team select
      predAwayTeamSelect.innerHTML = '<option value="">Select away team...</option>';
      teams.forEach(team => {
        const option = document.createElement("option");
        option.value = team;
        option.textContent = team;
        predAwayTeamSelect.appendChild(option);
      });
      predAwayTeamSelect.disabled = false;

      console.log(`[BIG5] Loaded ${teams.length} teams for prediction ${selectedLeague}`);
    });
  }

  // HISTORICAL league selection handler
  if (histLeagueSelect) {
    histLeagueSelect.addEventListener("change", (e) => {
      const selectedLeague = e.target.value;
      console.log("[BIG5] Historical league selected:", selectedLeague);

      if (!selectedLeague) {
        histHomeTeamSelect.disabled = true;
        histAwayTeamSelect.disabled = true;
        histHomeTeamSelect.innerHTML = '<option value="">Select league first...</option>';
        histAwayTeamSelect.innerHTML = '<option value="">Select league first...</option>';
        return;
      }

      const teams = LEAGUE_TEAMS[selectedLeague] || [];
      
      // Populate home team select
      histHomeTeamSelect.innerHTML = '<option value="">Select home team...</option>';
      teams.forEach(team => {
        const option = document.createElement("option");
        option.value = team;
        option.textContent = team;
        histHomeTeamSelect.appendChild(option);
      });
      histHomeTeamSelect.disabled = false;

      // Populate away team select
      histAwayTeamSelect.innerHTML = '<option value="">Select away team...</option>';
      teams.forEach(team => {
        const option = document.createElement("option");
        option.value = team;
        option.textContent = team;
        histAwayTeamSelect.appendChild(option);
      });
      histAwayTeamSelect.disabled = false;

      console.log(`[BIG5] Loaded ${teams.length} teams for historical ${selectedLeague}`);
    });
  }

  // Prediction form handler
  if (predictionForm) {
    predictionForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      console.log("[BIG5] Prediction form submitted");

      const homeTeam = predHomeTeamSelect.value;
      const awayTeam = predAwayTeamSelect.value;

      console.log("[BIG5] Team inputs:", { homeTeam, awayTeam });

      if (!homeTeam || !awayTeam) {
        showError("Please select both teams");
        return;
      }

      if (homeTeam === awayTeam) {
        showError("Please select different teams");
        return;
      }

      // Show loading state
      setLoadingState(predictBtn, true);
      hideResults();
      hideHistoricalResults();
      hideError();

      try {
        console.log("[BIG5] Making prediction request...");
        const response = await fetch("/predict", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            home_team: homeTeam,
            away_team: awayTeam,
          }),
        });

        console.log("[BIG5] Response status:", response.status);
        const data = await response.json();
        console.log("[BIG5] Response data:", data);

        if (!response.ok) {
          throw new Error(data.error || "Prediction failed");
        }

        displayResults(data, homeTeam, awayTeam);
      } catch (error) {
        console.error("[BIG5] Prediction error:", error);
        showError(error.message || "Failed to get prediction. Please try again.");
      } finally {
        setLoadingState(predictBtn, false);
      }
    });
  }

  // Historical form handler
  if (historicalForm) {
    historicalForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      console.log("[BIG5] Historical form submitted");

      const homeTeam = histHomeTeamSelect.value;
      const awayTeam = histAwayTeamSelect.value;
      const startDate = document.getElementById("startDate").value;
      const endDate = document.getElementById("endDate").value;

      console.log("[BIG5] Historical inputs:", { homeTeam, awayTeam, startDate, endDate });

      if (!homeTeam || !awayTeam) {
        showError("Please select both home and away teams");
        return;
      }

      if (homeTeam === awayTeam) {
        showError("Please select different teams");
        return;
      }

      // Show loading state
      setLoadingState(historicalBtn, true);
      hideResults();
      hideHistoricalResults();
      hideError();

      try {
        console.log("[BIG5] Making historical request...");
        const response = await fetch("/historical", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            home_team: homeTeam,
            away_team: awayTeam,
            start_date: startDate || null,
            end_date: endDate || null,
          }),
        });

        console.log("[BIG5] Response status:", response.status);
        const data = await response.json();
        console.log("[BIG5] Response data:", data);

        if (!response.ok) {
          throw new Error(data.error || "Historical search failed");
        }

        displayHistoricalResults(data);
      } catch (error) {
        console.error("[BIG5] Historical error:", error);
        showError(error.message || "Failed to retrieve historical matches. Please try again.");
      } finally {
        setLoadingState(historicalBtn, false);
      }
    });
  }

  function setLoadingState(button, loading) {
    if (!button) return;

    button.disabled = loading;
    const btnText = button.querySelector(".btn-text");
    const loadingSpinner = button.querySelector(".loading-spinner");
    
    if (loading) {
      if (btnText) btnText.style.display = "none";
      if (loadingSpinner) loadingSpinner.style.display = "flex";
    } else {
      if (btnText) btnText.style.display = "inline";
      if (loadingSpinner) loadingSpinner.style.display = "none";
    }
  }

  function displayResults(data, homeTeam, awayTeam) {
    console.log("[BIG5] Displaying prediction results:", data);

    // Update prediction text
    const predictionText = document.getElementById("predictionText");
    if (predictionText) {
      predictionText.textContent = `${data.prediction}`;
    }

    // Update confidence score
    const confidenceScore = document.getElementById("confidenceScore");
    if (confidenceScore && data.probabilities) {
      const maxProb = Math.max(...Object.values(data.probabilities));
      confidenceScore.textContent = `${Math.round(maxProb * 100)}%`;
    }

    // Update probability bars
    updateProbabilityBar("homeWinBar", "homeWinProb", data.probabilities["Home Win"]);
    updateProbabilityBar("drawBar", "drawProb", data.probabilities["Draw"]);
    updateProbabilityBar("awayWinBar", "awayWinProb", data.probabilities["Away Win"]);

    // Display features
    displayFeatures(data.features_used);

    // Show results
    if (resultsContainer) {
      resultsContainer.style.display = "block";
      resultsContainer.scrollIntoView({ behavior: "smooth" });
    }
  }

  function displayHistoricalResults(data) {
    console.log("[BIG5] Displaying historical results:", data);

    const container = document.getElementById("historicalMatchesContainer");
    if (!container) return;

    container.innerHTML = "";

    if (!data.matches || data.matches.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: var(--spacing-2xl); color: var(--text-secondary);">
          <p style="font-size: 1.125rem; margin-bottom: var(--spacing-md);">No matches found</p>
          <p style="font-size: 0.875rem;">Try adjusting your search criteria or date range</p>
        </div>
      `;
    } else {
      data.matches.forEach((match, index) => {
        const matchCard = document.createElement("div");
        matchCard.className = "historical-match-card";
        matchCard.style.cssText = `
          background: var(--surface-elevated);
          border: 1px solid var(--border);
          border-radius: var(--radius-lg);
          padding: var(--spacing-xl);
          margin-bottom: var(--spacing-lg);
        `;

        // Determine result styling
        let resultClass = "";
        let resultText = "";
        if (match.FTResult === "H") {
          resultClass = "home-win";
          resultText = "HOME WIN";
        } else if (match.FTResult === "A") {
          resultClass = "away-win";
          resultText = "AWAY WIN";
        } else {
          resultClass = "draw";
          resultText = "DRAW";
        }

        matchCard.innerHTML = `
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--spacing-lg); flex-wrap: wrap; gap: var(--spacing-md);">
            <div>
              <div style="font-size: 0.875rem; color: var(--text-muted); margin-bottom: var(--spacing-xs); font-weight: var(--font-weight-semibold); letter-spacing: 0.05em;">
                ${match.MatchDate || "N/A"}
              </div>
              <div style="font-size: 1.5rem; font-weight: var(--font-weight-bold); color: var(--text-primary); letter-spacing: -0.01em;">
                ${match.HomeTeam} ${match.FTHome !== "N/A" ? match.FTHome : "-"} - ${match.FTAway !== "N/A" ? match.FTAway : "-"} ${match.AwayTeam}
              </div>
            </div>
            <div style="background: var(--accent-primary); color: var(--background); padding: var(--spacing-sm) var(--spacing-lg); border-radius: var(--radius-md); font-weight: var(--font-weight-bold); font-size: 0.875rem; letter-spacing: 0.05em;">
              ${resultText}
            </div>
          </div>
          
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: var(--spacing-md); margin-top: var(--spacing-lg);">
            <div style="background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-md); padding: var(--spacing-md); text-align: center;">
              <div style="font-size: 0.75rem; font-weight: var(--font-weight-semibold); color: var(--text-muted); margin-bottom: var(--spacing-xs); letter-spacing: 0.1em;">SHOTS</div>
              <div style="font-size: 1.25rem; font-weight: var(--font-weight-bold); color: var(--text-primary);">${match.HomeShots !== "N/A" ? match.HomeShots : "-"} - ${match.AwayShots !== "N/A" ? match.AwayShots : "-"}</div>
            </div>
            <div style="background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-md); padding: var(--spacing-md); text-align: center;">
              <div style="font-size: 0.75rem; font-weight: var(--font-weight-semibold); color: var(--text-muted); margin-bottom: var(--spacing-xs); letter-spacing: 0.1em;">ON TARGET</div>
              <div style="font-size: 1.25rem; font-weight: var(--font-weight-bold); color: var(--text-primary);">${match.HomeTarget !== "N/A" ? match.HomeTarget : "-"} - ${match.AwayTarget !== "N/A" ? match.AwayTarget : "-"}</div>
            </div>
            <div style="background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-md); padding: var(--spacing-md); text-align: center;">
              <div style="font-size: 0.75rem; font-weight: var(--font-weight-semibold); color: var(--text-muted); margin-bottom: var(--spacing-xs); letter-spacing: 0.1em;">CORNERS</div>
              <div style="font-size: 1.25rem; font-weight: var(--font-weight-bold); color: var(--text-primary);">${match.HomeCorners !== "N/A" ? match.HomeCorners : "-"} - ${match.AwayCorners !== "N/A" ? match.AwayCorners : "-"}</div>
            </div>
            <div style="background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-md); padding: var(--spacing-md); text-align: center;">
              <div style="font-size: 0.75rem; font-weight: var(--font-weight-semibold); color: var(--text-muted); margin-bottom: var(--spacing-xs); letter-spacing: 0.1em;">FOULS</div>
              <div style="font-size: 1.25rem; font-weight: var(--font-weight-bold); color: var(--text-primary);">${match.HomeFouls !== "N/A" ? match.HomeFouls : "-"} - ${match.AwayFouls !== "N/A" ? match.AwayFouls : "-"}</div>
            </div>
            <div style="background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-md); padding: var(--spacing-md); text-align: center;">
              <div style="font-size: 0.75rem; font-weight: var(--font-weight-semibold); color: var(--text-muted); margin-bottom: var(--spacing-xs); letter-spacing: 0.1em;">YELLOW CARDS</div>
              <div style="font-size: 1.25rem; font-weight: var(--font-weight-bold); color: var(--text-primary);">${match.HomeYellow !== "N/A" ? match.HomeYellow : "-"} - ${match.AwayYellow !== "N/A" ? match.AwayYellow : "-"}</div>
            </div>
            <div style="background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-md); padding: var(--spacing-md); text-align: center;">
              <div style="font-size: 0.75rem; font-weight: var(--font-weight-semibold); color: var(--text-muted); margin-bottom: var(--spacing-xs); letter-spacing: 0.1em;">RED CARDS</div>
              <div style="font-size: 1.25rem; font-weight: var(--font-weight-bold); color: var(--text-primary);">${match.HomeRed !== "N/A" ? match.HomeRed : "-"} - ${match.AwayRed !== "N/A" ? match.AwayRed : "-"}</div>
            </div>
          </div>
        `;

        container.appendChild(matchCard);
      });
    }

    // Show historical results section
    if (historicalResultsContainer) {
      historicalResultsContainer.style.display = "block";
      historicalResultsContainer.scrollIntoView({ behavior: "smooth" });
    }
  }

  function updateProbabilityBar(barId, probId, probability) {
    const bar = document.getElementById(barId);
    const probElement = document.getElementById(probId);

    if (bar && probElement && probability !== undefined) {
      const percentage = Math.round(probability * 100);
      bar.style.width = `${percentage}%`;
      probElement.textContent = `${percentage}%`;
    }
  }

  function displayFeatures(features) {
    const featuresGrid = document.getElementById("featuresGrid");
    if (!featuresGrid) return;

    featuresGrid.innerHTML = "";

    Object.entries(features).forEach(([key, value]) => {
      const featureItem = document.createElement("div");
      featureItem.className = "feature-item";

      featureItem.innerHTML = `
        <span class="feature-label">${key}</span>
        <span class="feature-value">${value}</span>
      `;

      featuresGrid.appendChild(featureItem);
    });
  }

  function showError(message) {
    console.log("[BIG5] Showing error:", message);

    if (!errorContainer) {
      console.error("[BIG5] Error container not found!");
      return;
    }

    const errorMessage = errorContainer.querySelector(".error-message");
    if (errorMessage) {
      errorMessage.textContent = message;
    } else {
      errorContainer.textContent = message;
    }

    errorContainer.style.display = "flex";
  }

  function hideError() {
    if (errorContainer) {
      errorContainer.style.display = "none";
    }
  }

  function hideResults() {
    if (resultsContainer) {
      resultsContainer.style.display = "none";
    }
  }

  function hideHistoricalResults() {
    if (historicalResultsContainer) {
      historicalResultsContainer.style.display = "none";
    }
  }

  console.log("[BIG5] Big 5 Leagues predictor initialized successfully");
});