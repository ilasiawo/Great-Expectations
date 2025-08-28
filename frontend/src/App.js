import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { AppBar, Toolbar, Typography, Container, Box } from '@mui/material';
import { BarChart as BarChartIcon } from '@mui/icons-material';

// Import components
import TableExplorer from './components/TableExplorer';
import RuleManagement from './components/RuleManagement';
import ResultsDashboard from './components/ResultsDashboard';
import Navigation from './components/Navigation';

const theme = createTheme({
  palette: {
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
  },
});

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Router>
        <div className="App">
          <AppBar position="static">
            <Toolbar>
              <BarChartIcon sx={{ mr: 2 }} />
              <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
                AI Data Quality Assistant
              </Typography>
            </Toolbar>
          </AppBar>
          
          <Container maxWidth="xl" sx={{ mt: 3 }}>
            <Navigation />
            
            <Box sx={{ mt: 3 }}>
              <Routes>
                <Route path="/" element={<TableExplorer />} />
                <Route path="/tables" element={<TableExplorer />} />
                <Route path="/rules" element={<RuleManagement />} />
                <Route path="/results" element={<ResultsDashboard />} />
              </Routes>
            </Box>
          </Container>
        </div>
      </Router>
    </ThemeProvider>
  );
}

export default App;
