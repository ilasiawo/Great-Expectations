import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Alert,
  CircularProgress,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Divider
} from '@mui/material';
import {
  PlayArrow as PlayArrowIcon,
  Refresh as RefreshIcon,
  ExpandMore as ExpandMoreIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  Warning as WarningIcon,
  Info as InfoIcon,
  SmartToy as SmartToyIcon,
  Star as StarIcon
} from '@mui/icons-material';
import axios from '../config/axios';

const ResultsDashboard = () => {
  const [tables, setTables] = useState([]);
  const [selectedTable, setSelectedTable] = useState('');
  const [rules, setRules] = useState([]);
  const [selectedRules, setSelectedRules] = useState([]);
  const [executionResults, setExecutionResults] = useState(null);
  const [executing, setExecuting] = useState(false);
  const [error, setError] = useState(null);
  const [expandedRule, setExpandedRule] = useState(null);
  const [generatingAI, setGeneratingAI] = useState({}); // State to track AI generation status
  const [successMessage, setSuccessMessage] = useState(null); // Success messages

  // Helper function to format AI responses
  const formatAIResponse = (text) => {
    if (!text) return '';
    return text
      .replace(/```sql\s*/g, '')
      .replace(/```\s*/g, '')
      .replace(/\*\*(.*?)\*\*/g, '$1')
      .replace(/\n\s*\n/g, '\n\n')
      .trim();
  };

  // Parse AI response into structured format
  const parseAIResponse = (text) => {
    if (!text) return null;
    
    console.log('Parsing AI response:', text);
    console.log('Response type:', typeof text);
    console.log('Response length:', text.length);
    
    try {
      // First, try to extract JSON from markdown code blocks
      const jsonBlockMatch = text.match(/```json\s*([\s\S]*?)\s*```/);
      console.log('JSON block match:', jsonBlockMatch);
      
      if (jsonBlockMatch) {
        const jsonContent = jsonBlockMatch[1].trim();
        console.log('Extracted JSON content:', jsonContent);
        
        const jsonResponse = JSON.parse(jsonContent);
        console.log('Parsed JSON response:', jsonResponse);
        
        // Check if this is an intelligent rules response
        if (jsonResponse.rules) {
          return jsonResponse; // Return the full rules object
        }
        
        // Map JSON fields to our expected format for fix suggestions
        const result = {
          problemSummary: jsonResponse.problemSummary || null,
          sqlFix: jsonResponse.sqlFix || null,
          risks: jsonResponse.keyConsideration || null
        };
        
        console.log('Final parsed result (fix suggestions):', result);
        return result;
      }
      
      // If no code block, try to parse the entire text as JSON
      console.log('No JSON block found, trying to parse entire text as JSON');
      const jsonResponse = JSON.parse(text);
      
      // Check if this is an intelligent rules response
      if (jsonResponse.rules) {
        return jsonResponse; // Return the full rules object
      }
      
      // Map JSON fields to our expected format for fix suggestions
      const result = {
        problemSummary: jsonResponse.problemSummary || null,
        sqlFix: jsonResponse.sqlFix || null,
        risks: jsonResponse.keyConsideration || null
      };
      
      console.log('Final parsed result (direct JSON, fix suggestions):', result);
      return result;
    } catch (error) {
      console.log('Failed to parse as JSON, falling back to text parsing:', error);
      
      // Fallback to text parsing if JSON fails
      const result = {};
      
      // Extract SQL from code blocks
      const sqlMatch = text.match(/```sql\s*([\s\S]*?)\s*```/);
      if (sqlMatch) {
        result.sqlFix = sqlMatch[1].trim();
      }
      
      // Simple text parsing for other fields
      if (text.includes('Problem Summary:')) {
        const start = text.indexOf('Problem Summary:') + 'Problem Summary:'.length;
        const end = text.indexOf('\n', start);
        result.problemSummary = text.substring(start, end > start ? end : undefined).trim();
      }
      
      if (text.includes('Key Consideration:')) {
        const start = text.indexOf('Key Consideration:') + 'Key Consideration:'.length;
        const end = text.indexOf('\n', start);
        result.risks = text.substring(start, end > start ? end : undefined).trim();
      }
      
      console.log('Fallback parsing result:', result);
      return result;
    }
  };

  // AI-powered fix suggestions
  const handleAISuggestFix = async (result) => {
    const ruleId = result.rule_id;
    if (generatingAI[ruleId]) {
      return; // Prevent multiple clicks
    }

    setGeneratingAI(prev => ({ ...prev, [ruleId]: true }));
    setError(null);
    
    try {
      const response = await axios.post('/api/v1/ai/suggest-fix', {
        table_name: selectedTable,
        rule_name: result.rule_name,
        rule_type: result.rule_type,
        failure_details: result.failure_details,
        sample_failing_data: result.sample_failing_data || []
      });

      console.log('Backend response:', response);
      console.log('Response data:', response.data);
      console.log('AI suggestions text:', response.data.response);
      
      // Update the result with AI suggestions
      setExecutionResults(prev => ({
        ...prev,
        results: prev.results.map(r => 
          r.rule_id === result.rule_id 
            ? { ...r, aiSuggestions: response.data.response }
            : r
        )
      }));
    } catch (err) {
      setError('Failed to get AI suggestions');
      console.error('Error getting AI suggestions:', err);
    } finally {
      setGeneratingAI(prev => ({ ...prev, [ruleId]: false }));
    }
  };



  // Fetch tables on component mount
  useEffect(() => {
    fetchTables();
  }, []);

  // Fetch rules when table changes
  useEffect(() => {
    if (selectedTable) {
      fetchRules(selectedTable);
      fetchLatestResults(selectedTable);
    }
  }, [selectedTable]);

  const fetchTables = async () => {
    try {
      const response = await axios.get('/api/v1/tables/');
      setTables(response.data);
      if (response.data.length > 0) {
        setSelectedTable(response.data[0]);
      }
    } catch (err) {
      setError('Failed to fetch tables');
      console.error('Error fetching tables:', err);
    }
  };

  const fetchRules = async (tableName) => {
    if (!tableName) return;
    
    try {
      const response = await axios.get(`/api/v1/rules/${tableName}`);
      setRules(response.data);
      setSelectedRules(response.data.map(rule => rule.id));
    } catch (err) {
      setError(`Failed to fetch rules for table '${tableName}'`);
      console.error('Error fetching rules:', err);
    }
  };

  const fetchLatestResults = async (tableName) => {
    if (!tableName) return;
    
    try {
      const response = await axios.get(`/api/v1/results/${tableName}/latest`);
      setExecutionResults(response.data);
    } catch (err) {
      // No results yet, that's okay
      setExecutionResults(null);
    }
  };

  const handleRunRules = async () => {
    if (selectedRules.length === 0) {
      setError('Please select at least one rule to execute');
      return;
    }

    setExecuting(true);
    setError(null);
    
    try {
      const response = await axios.post(`/api/v1/results/${selectedTable}/run-rules`, {
        table_name: selectedTable,
        rule_ids: selectedRules,
        description: 'Manual execution'
      });
      
      setExecutionResults(response.data);
    } catch (err) {
      setError('Failed to execute rules');
      console.error('Error executing rules:', err);
    } finally {
      setExecuting(false);
    }
  };

  const handleRuleSelection = (ruleId) => {
    setSelectedRules(prev => 
      prev.includes(ruleId) 
        ? prev.filter(id => id !== ruleId)
        : [...prev, ruleId]
    );
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'passed': return 'success';
      case 'failed': return 'error';
      case 'error': return 'warning';
      default: return 'default';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'passed': return <CheckCircleIcon color="success" />;
      case 'failed': return <ErrorIcon color="error" />;
      case 'error': return <WarningIcon color="warning" />;
      default: return <InfoIcon />;
    }
  };

  if (!selectedTable) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Results Dashboard
      </Typography>
      <Typography variant="body1" color="text.secondary" paragraph>
        View validation results, run rules, and get AI-powered fix suggestions.
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {successMessage && (
        <Alert severity="success" sx={{ mb: 3 }} onClose={() => setSuccessMessage(null)}>
          {successMessage}
        </Alert>
      )}

      <Grid container spacing={3}>
        {/* Table Selection and Rule Selection */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Grid container spacing={2} alignItems="center">
                <Grid item xs={12} md={4}>
                  <FormControl fullWidth>
                    <InputLabel>Select Table</InputLabel>
                    <Select
                      value={selectedTable}
                      onChange={(e) => setSelectedTable(e.target.value)}
                      label="Select Table"
                    >
                      {tables.map((table) => (
                        <MenuItem key={table} value={table}>
                          {table}
                        </MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                </Grid>
                <Grid item xs={12} md={8}>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                    Select rules to execute:
                  </Typography>
                  <Box display="flex" gap={1} flexWrap="wrap">
                    {rules.map((rule) => (
                      <Chip
                        key={rule.id}
                        label={rule.name}
                        onClick={() => handleRuleSelection(rule.id)}
                        color={selectedRules.includes(rule.id) ? 'primary' : 'default'}
                        variant={selectedRules.includes(rule.id) ? 'filled' : 'outlined'}
                        sx={{ cursor: 'pointer' }}
                      />
                    ))}
                  </Box>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>

        {/* Action Buttons */}
        <Grid item xs={12}>
          <Box display="flex" gap={2} justifyContent="flex-end">
            <Button
              variant="outlined"
              startIcon={<RefreshIcon />}
              onClick={() => fetchLatestResults(selectedTable)}
            >
              Refresh
            </Button>
            <Button
              variant="contained"
              startIcon={<PlayArrowIcon />}
              onClick={handleRunRules}
              disabled={executing || selectedRules.length === 0}
            >
              {executing ? 'Executing...' : 'Run Rules'}
            </Button>
          </Box>
        </Grid>

        {/* Detailed Results */}
        {executionResults && (
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Validation Results
                </Typography>
                
                {executionResults.results.map((result) => (
                  <Accordion key={result.rule_id} expanded={expandedRule === result.rule_id}>
                    <AccordionSummary
                      expandIcon={<ExpandMoreIcon />}
                      onClick={() => setExpandedRule(expandedRule === result.rule_id ? null : result.rule_id)}
                    >
                      <Box display="flex" alignItems="center" gap={2} sx={{ width: '100%' }}>
                        {getStatusIcon(result.status)}
                        <Box sx={{ flexGrow: 1 }}>
                          <Typography variant="subtitle1" fontWeight="medium">
                            {result.rule_name}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            {result.rule_type} • {result.total_count} rows processed
                          </Typography>
                        </Box>
                        <Box display="flex" gap={1}>
                          <Chip 
                            label={result.status.toUpperCase()} 
                            color={getStatusColor(result.status)}
                            size="small"
                          />
                          <Chip 
                            label={`${result.success_count}/${result.total_count}`}
                            variant="outlined"
                            size="small"
                          />
                        </Box>
                      </Box>
                    </AccordionSummary>
                    <AccordionDetails>
                      <Grid container spacing={2}>
                        <Grid item xs={12} md={6}>
                          <Typography variant="subtitle2" gutterBottom>
                            Execution Details
                          </Typography>
                          <Box display="flex" flexDirection="column" gap={1}>
                            <Box display="flex" justifyContent="space-between">
                              <Typography>Success Count:</Typography>
                              <Typography fontWeight="bold">{result.success_count}</Typography>
                            </Box>
                            <Box display="flex" justifyContent="space-between">
                              <Typography>Failure Count:</Typography>
                              <Typography fontWeight="bold" color="error.main">{result.failure_count}</Typography>
                            </Box>
                            <Box display="flex" justifyContent="space-between">
                              <Typography>Execution Time:</Typography>
                              <Typography fontWeight="bold">{result.execution_time}s</Typography>
                            </Box>
                          </Box>
                        </Grid>

                        {/* AI-Powered Fix Suggestions */}
                        {result.failure_count > 0 && (
                          <Grid item xs={12}>
                            <Divider sx={{ my: 2 }} />
                            <Box display="flex" alignItems="center" gap={1} sx={{ mb: 2 }}>
                              <StarIcon sx={{ color: '#FFD700', fontSize: 24, filter: 'drop-shadow(0 0 4px rgba(255, 215, 0, 0.6))' }} />
                              <Typography variant="h6" color="primary.main" fontWeight="bold">
                                AI-Powered Fix Suggestions
                              </Typography>
                            </Box>
                            
                            {/* AI Fix Suggestions */}
                            <Box display="flex" gap={2} flexWrap="wrap" sx={{ mb: 3 }}>
                              {!result.aiSuggestions && (
                                <Button
                                  variant="contained"
                                  startIcon={generatingAI[result.rule_id] ? <CircularProgress size={20} color="inherit" /> : <SmartToyIcon />}
                                  onClick={() => handleAISuggestFix(result)}
                                  disabled={generatingAI[result.rule_id]}
                                  size="medium"
                                  sx={{
                                    background: 'linear-gradient(45deg, #2196F3 30%, #21CBF3 90%)',
                                    boxShadow: '0 3px 5px 2px rgba(33, 203, 243, .3)',
                                    '&:hover': {
                                      background: 'linear-gradient(45deg, #1976D2 30%, #00BCD4 90%)',
                                    }
                                  }}
                                >
                                  {generatingAI[result.rule_id] ? 'Generating...' : 'Get AI-Powered Fix Suggestions'}
                                </Button>
                              )}
                            </Box>
                            
                            {/* AI Suggestions Display */}
                            {result.aiSuggestions && (
                              <Box sx={{ mb: 2 }}>
                                <Box display="flex" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
                                  <Typography variant="subtitle2" color="text.secondary">
                                    AI Suggestions Generated
                                  </Typography>
                                  <Button
                                    variant="outlined"
                                    size="small"
                                    startIcon={<RefreshIcon />}
                                    onClick={() => handleAISuggestFix(result)}
                                    disabled={generatingAI[result.rule_id]}
                                  >
                                    Refresh
                                  </Button>
                                </Box>
                                <Card 
                                  variant="outlined" 
                                  sx={{ 
                                    background: 'linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)',
                                    border: '2px solid #e3f2fd',
                                    borderRadius: 2,
                                    position: 'relative',
                                    overflow: 'hidden'
                                  }}
                                >
                                  <Box
                                    sx={{
                                      position: 'absolute',
                                      top: 0,
                                      right: 0,
                                      width: 0,
                                      height: 0,
                                      borderLeft: '20px solid transparent',
                                      borderRight: '20px solid #e3f2fd',
                                      borderTop: '20px solid #e3f2fd'
                                    }}
                                  />
                                  <CardContent sx={{ p: 3 }}>
                                    {(() => {
                                      const parsedAI = parseAIResponse(result.aiSuggestions);
                                      console.log('Raw AI Response:', result.aiSuggestions); // Debug raw response
                                      console.log('Parsed AI Response:', parsedAI); // Debug parsed result
                                      if (parsedAI) {
                                        return (
                                          <Box>
                                            {/* Problem Summary */}
                                            {parsedAI.problemSummary && (
                                              <Box sx={{ mb: 3 }}>
                                                <Typography variant="subtitle1" fontWeight="bold" color="error.main" gutterBottom>
                                                  🚨 Problem Summary
                                                </Typography>
                                                <Typography variant="body1" sx={{ pl: 2, borderLeft: '3px solid #f44336' }}>
                                                  {parsedAI.problemSummary}
                                                </Typography>
                                              </Box>
                                            )}
                                            
                                            {/* SQL Fix */}
                                            {parsedAI.sqlFix && (
                                              <Box sx={{ mb: 3 }}>
                                                <Typography variant="subtitle1" fontWeight="bold" color="success.main" gutterBottom>
                                                  🛠️ SQL Fix
                                                </Typography>
                                                <Paper 
                                                  variant="outlined" 
                                                  sx={{ 
                                                    p: 2, 
                                                    bgcolor: '#f8f9fa',
                                                    border: '1px solid #dee2e6',
                                                    borderRadius: 1
                                                  }}
                                                >
                                                  <Typography
                                                    variant="body2"
                                                    component="pre"
                                                    sx={{
                                                      fontFamily: 'Monaco, Menlo, "Ubuntu Mono", monospace',
                                                      fontSize: '0.875rem',
                                                      whiteSpace: 'pre-wrap',
                                                      wordBreak: 'break-word',
                                                      color: '#495057',
                                                      margin: 0
                                                    }}
                                                  >
                                                    {parsedAI.sqlFix}
                                                  </Typography>
                                                </Paper>
                                              </Box>
                                            )}
                                            
                                            {/* Key Consideration */}
                                            {parsedAI.risks && (
                                              <Box sx={{ mb: 3 }}>
                                                <Typography variant="subtitle1" fontWeight="bold" color="warning.main" gutterBottom>
                                                  ⚠️ Key Consideration
                                                </Typography>
                                                <Typography variant="body1" sx={{ pl: 2, borderLeft: '3px solid #ff9800' }}>
                                                  {parsedAI.risks}
                                                </Typography>
                                              </Box>
                                            )}
                                          </Box>
                                        );
                                      } else {
                                        // Fallback to raw text if parsing fails
                                        return (
                                          <Typography variant="body2" component="div" sx={{ whiteSpace: 'pre-line' }}>
                                            {formatAIResponse(result.aiSuggestions)}
                                          </Typography>
                                        );
                                      }
                                    })()}
                                  </CardContent>
                                </Card>
                              </Box>
                            )}


                          </Grid>
                        )}

                        {/* Sample Failing Data */}
                        {result.sample_failing_data && result.sample_failing_data.length > 0 && (
                          <Grid item xs={12}>
                            <Divider sx={{ my: 2 }} />
                            <Typography variant="subtitle2" gutterBottom>
                              Sample Failing Data ({result.failure_count} failed validations)
                            </Typography>
                            <TableContainer component={Paper} variant="outlined">
                              <Table size="small">
                                <TableHead>
                                  <TableRow>
                                    {Object.keys(result.sample_failing_data[0] || {}).map((key) => (
                                      <TableCell key={key}>
                                        <Typography variant="subtitle2" fontWeight="bold">
                                          {key}
                                        </Typography>
                                      </TableCell>
                                    ))}
                                  </TableRow>
                                </TableHead>
                                <TableBody>
                                  {result.sample_failing_data.map((row, index) => (
                                    <TableRow key={index}>
                                      {Object.values(row).map((value, colIndex) => (
                                        <TableCell key={colIndex}>
                                          {value === null ? (
                                            <Chip label="NULL" size="small" color="error" variant="outlined" />
                                          ) : (
                                            <Typography variant="body2">
                                              {String(value)}
                                            </Typography>
                                          )}
                                        </TableCell>
                                      ))}
                                    </TableRow>
                                  ))}
                                </TableBody>
                              </Table>
                            </TableContainer>
                          </Grid>
                        )}
                      </Grid>
                    </AccordionDetails>
                  </Accordion>
                ))}
              </CardContent>
            </Card>
          </Grid>
        )}

        {/* No Results State */}
        {!executionResults && !executing && (
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Box display="flex" flexDirection="column" alignItems="center" py={4}>
                  <InfoIcon sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
                  <Typography variant="h6" color="text.secondary" gutterBottom>
                    No Results Available
                  </Typography>
                  <Typography variant="body2" color="text.secondary" textAlign="center" sx={{ mb: 2 }}>
                    Select rules and click "Run Rules" to start validation
                  </Typography>
                  <Button
                    variant="contained"
                    startIcon={<PlayArrowIcon />}
                    onClick={handleRunRules}
                    disabled={selectedRules.length === 0}
                  >
                    Run Rules
                  </Button>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        )}
      </Grid>
    </Box>
  );
};

export default ResultsDashboard;