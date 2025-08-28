import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Tabs,
  Tab,
  Box,
  Paper,
  Typography
} from '@mui/material';
import {
  TableChart as TableChartIcon,
  Settings as SettingsIcon,
  Assessment as AssessmentIcon
} from '@mui/icons-material';

function Navigation() {
  const navigate = useNavigate();
  const location = useLocation();
  
  const [value, setValue] = useState(() => {
    // Set initial tab based on current route
    if (location.pathname === '/' || location.pathname === '/tables') return 0;
    if (location.pathname === '/rules') return 1;
    if (location.pathname === '/results') return 2;
    return 0;
  });

  const handleChange = (event, newValue) => {
    setValue(newValue);
    switch (newValue) {
      case 0:
        navigate('/tables');
        break;
      case 1:
        navigate('/rules');
        break;
      case 2:
        navigate('/results');
        break;
      default:
        navigate('/tables');
    }
  };

  return (
    <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
      <Tabs 
        value={value} 
        onChange={handleChange} 
        aria-label="Data Quality Assistant Navigation"
        variant="fullWidth"
      >
        <Tab 
          icon={<TableChartIcon />} 
          label="Table Explorer" 
          iconPosition="start"
        />
        <Tab 
          icon={<SettingsIcon />} 
          label="Rule Management" 
          iconPosition="start"
        />
        <Tab 
          icon={<AssessmentIcon />} 
          label="Results Dashboard" 
          iconPosition="start"
        />
      </Tabs>
    </Box>
  );
}

export default Navigation;
