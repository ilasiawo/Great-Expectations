import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  Button,
  TextField,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  IconButton,
  Tooltip,
  Alert,
  CircularProgress,
  Divider,
  Tabs,
  Tab,
  FormControl,
  InputLabel,
  Select,
  MenuItem
} from '@mui/material';
import {
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  Settings as SettingsIcon,
  SmartToy as SmartToyIcon,
  FileDownload as FileDownloadIcon,
  FileUpload as FileUploadIcon,
  Refresh as RefreshIcon,
  DataObject as DataObjectIcon,
  Schema as SchemaIcon
} from '@mui/icons-material';
import axios from '../config/axios';

function RuleManagement() {
  const [tables, setTables] = useState([]);
  const [selectedTable, setSelectedTable] = useState('');
  const [rules, setRules] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  
  // Data context for rule creation
  const [tableSchema, setTableSchema] = useState(null);
  const [sampleData, setSampleData] = useState([]);
  const [dataLoading, setDataLoading] = useState(false);
  
  // Dialog states
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [aiDialogOpen, setAiDialogOpen] = useState(false);
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  
  // Form states
  const [ruleForm, setRuleForm] = useState({
    name: '',
    description: '',
    column: '',
    rule_type: '',
    parameters: {},
    ge_config: {}
  });
  const [selectedRule, setSelectedRule] = useState(null);

  // AI Rule Generation states
  const [aiGenerating, setAiGenerating] = useState(false);
  const [aiGeneratedRules, setAiGeneratedRules] = useState([]);
  const [aiError, setAiError] = useState(null);
  const [aiSuccess, setAiSuccess] = useState(null);

  // Import states
  const [importFile, setImportFile] = useState(null);
  const [importTable, setImportTable] = useState('');
  const [importing, setImporting] = useState(false);

  useEffect(() => {
    fetchTables();
  }, []);

  useEffect(() => {
    if (selectedTable) {
      fetchRules(selectedTable);
      fetchTableContext(selectedTable);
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
    try {
      setLoading(true);
      const response = await axios.get(`/api/v1/rules/${tableName}`);
      setRules(response.data);
      setError(null);
    } catch (err) {
      setError('Failed to fetch rules');
      console.error('Error fetching rules:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchTableContext = async (tableName) => {
    if (!tableName) return;
    
    setDataLoading(true);
    try {
      const [schemaResponse, sampleResponse] = await Promise.all([
        axios.get(`/api/v1/tables/${tableName}/schema`),
        axios.get(`/api/v1/tables/${tableName}/sample`)
      ]);
      
      setTableSchema(schemaResponse.data);
      setSampleData(sampleResponse.data);
    } catch (err) {
      console.error('Error fetching table context:', err);
    } finally {
      setDataLoading(false);
    }
  };

  const handleCreateRule = async () => {
    try {
      await axios.post(`/api/v1/rules/${selectedTable}`, ruleForm);
      setCreateDialogOpen(false);
      setRuleForm({ name: '', description: '', column: '', rule_type: '', parameters: {}, ge_config: {} });
      fetchRules(selectedTable);
    } catch (err) {
      setError('Failed to create rule');
      console.error('Error creating rule:', err);
    }
  };

  const handleEditRule = async () => {
    try {
      await axios.put(`/api/v1/rules/${selectedTable}/${selectedRule.id}`, ruleForm);
      setEditDialogOpen(false);
      setSelectedRule(null);
      setRuleForm({ name: '', description: '', column: '', rule_type: '', parameters: {}, ge_config: {} });
      fetchRules(selectedTable);
    } catch (err) {
      setError('Failed to update rule');
      console.error('Error updating rule:', err);
    }
  };

  const handleDeleteRule = async (ruleId) => {
    if (window.confirm('Are you sure you want to delete this rule?')) {
      try {
        await axios.delete(`/api/v1/rules/${selectedTable}/${ruleId}`);
        fetchRules(selectedTable);
      } catch (err) {
        setError('Failed to delete rule');
        console.error('Error deleting rule:', err);
      }
    }
  };

  const handleExportRules = async () => {
    try {
      const response = await axios.get(`/api/v1/rules/${selectedTable}/export`);
      const dataStr = JSON.stringify(response.data, null, 2);
      const dataBlob = new Blob([dataStr], { type: 'application/json' });
      const url = URL.createObjectURL(dataBlob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${selectedTable}_rules.json`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError('Failed to export rules');
      console.error('Error exporting rules:', err);
    }
  };

  const handleAIGenerateRules = async () => {
    if (!selectedTable || !tableSchema || sampleData.length === 0) {
      setAiError('Please select a table and ensure schema and sample data are loaded');
      return;
    }

    setAiGenerating(true);
    setAiError(null);
    setAiSuccess(null);
    
    try {
      const response = await axios.post('/api/v1/ai/generate-rule', {
        table_name: selectedTable,
        table_schema: tableSchema.columns,
        sample_data: sampleData.slice(0, 10), // Limit to 10 rows for AI analysis
        natural_language_description: `Generate data quality rules for ${selectedTable} table`
      });

      // Parse the AI response and extract rules
      let aiResponse;
      let responseText = response.data.response;
      
      console.log('Raw AI response:', response.data.response);
      
      // Handle markdown-wrapped JSON responses (```json ... ```)
      if (responseText.includes('```json')) {
        const jsonMatch = responseText.match(/```json\s*([\s\S]*?)\s*```/);
        if (jsonMatch) {
          responseText = jsonMatch[1].trim();
          console.log('Extracted JSON from markdown:', responseText);
        }
      }
      
      try {
        aiResponse = JSON.parse(responseText);
        console.log('Parsed AI response:', aiResponse);
      } catch (parseError) {
        console.log('Failed to parse AI response as JSON:', parseError);
        console.log('Response text:', responseText);
        // If response is not JSON, create a structured rule
        aiResponse = {
          rule_name: `AI_Generated_Rule_${Date.now()}`,
          description: response.data.response,
          rule_type: 'custom',
          parameters: {},
          ge_config: {}
        };
      }

      // Create the rule using the AI-generated content
      const newRule = {
        name: aiResponse.rule_name || `AI_Generated_Rule_${Date.now()}`,
        description: aiResponse.description || 'AI-generated rule',
        column: aiResponse.parameters?.column || aiResponse.column || tableSchema.columns[0]?.name || '',
        rule_type: aiResponse.rule_type || 'custom',
        parameters: aiResponse.parameters || {},
        ge_config: aiResponse.ge_config || {}
      };
      
      console.log('Creating rule with:', newRule);

      // Add the rule to the table
      await axios.post(`/api/v1/rules/${selectedTable}`, newRule);
      
      // Show success message
      setError(null);
      setAiError(null);
      setAiSuccess(`Successfully generated rule: "${newRule.name}" for column "${newRule.column}"`);
      
      // Refresh rules and close dialog
      fetchRules(selectedTable);
      setAiDialogOpen(false);
      setAiGeneratedRules([]);
      
    } catch (err) {
      setAiError(`Failed to generate AI rules: ${err.response?.data?.detail || err.message}`);
      console.error('AI rule generation error:', err);
    } finally {
      setAiGenerating(false);
    }
  };

  const handleImportRules = async () => {
    if (!importFile || !importTable) {
      setAiError('Please select a file and target table');
      return;
    }

    setImporting(true);
    setAiError(null);

    try {
      const fileReader = new FileReader();
      fileReader.onload = async (e) => {
        try {
          const rulesData = JSON.parse(e.target.result);
          
          // Import each rule
          for (const rule of rulesData) {
            await axios.post(`/api/v1/rules/${importTable}`, rule);
          }
          
          // Refresh rules if importing to current table
          if (importTable === selectedTable) {
            fetchRules(selectedTable);
          }
          
          setImportDialogOpen(false);
          setImportFile(null);
          setImportTable('');
          
        } catch (parseError) {
          setAiError('Invalid JSON file format');
        }
      };
      
      fileReader.readAsText(importFile);
      
    } catch (err) {
      setAiError(`Failed to import rules: ${err.response?.data?.detail || err.message}`);
      console.error('Import error:', err);
    } finally {
      setImporting(false);
    }
  };

  const openEditDialog = (rule) => {
    setSelectedRule(rule);
    setRuleForm({
      name: rule.name,
      description: rule.description,
      column: rule.column,
      rule_type: rule.rule_type,
      parameters: rule.parameters,
      ge_config: rule.ge_config
    });
    setEditDialogOpen(true);
  };

  const resetForm = () => {
    setRuleForm({
      name: '',
      description: '',
      column: '',
      rule_type: '',
      parameters: {},
      ge_config: {}
    });
  };

  return (
    <div>
      <Typography variant="h4" gutterBottom>
        Rule Management
      </Typography>
      <Typography variant="body1" color="text.secondary" paragraph>
        Create, manage, and import data quality rules for your tables. Use AI assistance to generate rules automatically.
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}
      
      {aiSuccess && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setAiSuccess(null)}>
          {aiSuccess}
        </Alert>
      )}

      {/* Table Selection */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={6}>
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
            <Grid item xs={12} md={6}>
              <Box display="flex" gap={1}>
                <Button
                  variant="contained"
                  startIcon={<AddIcon />}
                  onClick={() => setCreateDialogOpen(true)}
                  disabled={!selectedTable}
                >
                  Create Rule
                </Button>
                <Button
                  variant="outlined"
                  startIcon={<SmartToyIcon />}
                  onClick={() => setAiDialogOpen(true)}
                  disabled={!selectedTable}
                >
                  AI Generate
                </Button>
                <Button
                  variant="outlined"
                  startIcon={<FileUploadIcon />}
                  onClick={() => setImportDialogOpen(true)}
                  disabled={!selectedTable}
                >
                  Import
                </Button>
                <Button
                  variant="outlined"
                  startIcon={<FileDownloadIcon />}
                  onClick={handleExportRules}
                  disabled={!selectedTable || rules.length === 0}
                >
                  Export
                </Button>
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Main Content - Rules and Data Context */}
      {selectedTable && (
        <Grid container spacing={3}>
          {/* Rules Table */}
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Rules for {selectedTable}
                </Typography>
                
                {loading ? (
                  <Box display="flex" justifyContent="center" p={3}>
                    <CircularProgress />
                  </Box>
                ) : rules.length === 0 ? (
                  <Typography color="text.secondary" align="center" p={3}>
                    No rules found for this table. Create your first rule to get started.
                  </Typography>
                ) : (
                  <TableContainer component={Paper} variant="outlined">
                    <Table>
                      <TableHead>
                        <TableRow>
                          <TableCell><strong>Name</strong></TableCell>
                          <TableCell><strong>Description</strong></TableCell>
                          <TableCell><strong>Column</strong></TableCell>
                          <TableCell><strong>Type</strong></TableCell>
                          <TableCell><strong>Parameters</strong></TableCell>
                          <TableCell><strong>Actions</strong></TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {rules.map((rule) => (
                          <TableRow key={rule.id}>
                            <TableCell>{rule.name}</TableCell>
                            <TableCell>{rule.description}</TableCell>
                            <TableCell>{rule.column}</TableCell>
                            <TableCell>
                              <Chip label={rule.rule_type} size="small" variant="outlined" />
                            </TableCell>
                            <TableCell>
                              {rule.parameters && Object.keys(rule.parameters).length > 0 ? (
                                <Tooltip title={
                                  <Box>
                                    <Typography variant="subtitle2" gutterBottom>Rule Parameters:</Typography>
                                    {Object.entries(rule.parameters).map(([key, value]) => (
                                      <Typography key={key} variant="body2">
                                        <strong>{key}:</strong> {String(value)}
                                      </Typography>
                                    ))}
                                  </Box>
                                }>
                                  <Box>
                                    {Object.entries(rule.parameters).slice(0, 2).map(([key, value]) => (
                                      <Typography key={key} variant="caption" display="block">
                                        <strong>{key}:</strong> {String(value)}
                                      </Typography>
                                    ))}
                                    {Object.keys(rule.parameters).length > 2 && (
                                      <Typography variant="caption" color="text.secondary">
                                        +{Object.keys(rule.parameters).length - 2} more
                                      </Typography>
                                    )}
                                  </Box>
                                </Tooltip>
                              ) : (
                                <Typography variant="caption" color="text.secondary">
                                  No parameters
                                </Typography>
                              )}
                            </TableCell>
                            <TableCell>
                              <Box display="flex" gap={1}>
                                <Tooltip title="Edit Rule">
                                  <IconButton size="small" onClick={() => openEditDialog(rule)}>
                                    <EditIcon />
                                  </IconButton>
                                </Tooltip>
                                <Tooltip title="Delete Rule">
                                  <IconButton size="small" color="error" onClick={() => handleDeleteRule(rule.id)}>
                                    <DeleteIcon />
                                  </IconButton>
                                </Tooltip>
                              </Box>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                )}
              </CardContent>
            </Card>
          </Grid>

          {/* Data Context Panel */}
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Data Context for {selectedTable}
                </Typography>
                
                {dataLoading ? (
                  <Box display="flex" justifyContent="center" p={3}>
                    <CircularProgress />
                  </Box>
                ) : (
                  <Box>
                    {/* Schema Summary */}
                    <Box sx={{ mb: 2 }}>
                      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                        <SchemaIcon sx={{ mr: 1, verticalAlign: 'middle', fontSize: 16 }} />
                        Schema ({tableSchema?.columns?.length || 0} columns)
                      </Typography>
                      <Box display="flex" flexWrap="wrap" gap={1}>
                        {tableSchema?.columns?.slice(0, 5).map((col, idx) => (
                          <Chip 
                            key={idx} 
                            label={`${col.name}: ${col.type}`} 
                            size="small" 
                            variant="outlined"
                            onClick={() => setRuleForm(prev => ({ ...prev, column: col.name }))}
                            sx={{ cursor: 'pointer' }}
                          />
                        ))}
                        {tableSchema?.columns?.length > 5 && (
                          <Chip label={`+${tableSchema.columns.length - 5} more`} size="small" />
                        )}
                      </Box>
                    </Box>

                    <Divider sx={{ my: 2 }} />

                    {/* Sample Data Preview */}
                    <Box>
                      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                        <DataObjectIcon sx={{ mr: 1, verticalAlign: 'middle', fontSize: 16 }} />
                        Sample Data ({sampleData.length} rows)
                      </Typography>
                      {sampleData.length > 0 && (
                        <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 200 }}>
                          <Table size="small">
                            <TableHead>
                              <TableRow>
                                {Object.keys(sampleData[0]).slice(0, 4).map((key) => (
                                  <TableCell key={key} size="small">
                                    <Typography variant="caption" fontWeight="bold">
                                      {key}
                                    </Typography>
                                  </TableCell>
                                ))}
                                {Object.keys(sampleData[0]).length > 4 && (
                                  <TableCell size="small">
                                    <Typography variant="caption">...</Typography>
                                  </TableCell>
                                )}
                              </TableRow>
                            </TableHead>
                            <TableBody>
                              {sampleData.slice(0, 3).map((row, index) => (
                                <TableRow key={index}>
                                  {Object.values(row).slice(0, 4).map((value, colIndex) => (
                                    <TableCell key={colIndex} size="small">
                                      <Typography variant="caption" noWrap>
                                        {value === null ? 'NULL' : String(value)}
                                      </Typography>
                                    </TableCell>
                                  ))}
                                  {Object.keys(sampleData[0]).length > 4 && (
                                    <TableCell size="small">
                                      <Typography variant="caption">...</Typography>
                                    </TableCell>
                                  )}
                                </TableRow>
                              ))}
                            </TableBody>
                          </Table>
                        </TableContainer>
                      )}
                    </Box>
                  </Box>
                )}
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}

      {/* Create Rule Dialog */}
      <Dialog open={createDialogOpen} onClose={() => setCreateDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>Create New Rule</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Rule Name"
                value={ruleForm.name}
                onChange={(e) => setRuleForm({ ...ruleForm, name: e.target.value })}
                margin="normal"
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Column"
                value={ruleForm.column}
                onChange={(e) => setRuleForm({ ...ruleForm, column: e.target.value })}
                margin="normal"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Description"
                value={ruleForm.description}
                onChange={(e) => setRuleForm({ ...ruleForm, description: e.target.value })}
                margin="normal"
                multiline
                rows={2}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <FormControl fullWidth margin="normal">
                <InputLabel>Rule Type</InputLabel>
                <Select
                  value={ruleForm.rule_type}
                  onChange={(e) => setRuleForm({ ...ruleForm, rule_type: e.target.value })}
                  label="Rule Type"
                >
                  <MenuItem value="not_null">Not Null</MenuItem>
                  <MenuItem value="unique">Unique</MenuItem>
                  <MenuItem value="range">Range</MenuItem>
                  <MenuItem value="regex">Regex Pattern</MenuItem>
                  <MenuItem value="custom">Custom</MenuItem>
                </Select>
              </FormControl>
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleCreateRule} variant="contained">Create Rule</Button>
        </DialogActions>
      </Dialog>

      {/* Edit Rule Dialog */}
      <Dialog open={editDialogOpen} onClose={() => setEditDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>Edit Rule</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Rule Name"
                value={ruleForm.name}
                onChange={(e) => setRuleForm({ ...ruleForm, name: e.target.value })}
                margin="normal"
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Column"
                value={ruleForm.column}
                onChange={(e) => setRuleForm({ ...ruleForm, column: e.target.value })}
                margin="normal"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Description"
                value={ruleForm.description}
                onChange={(e) => setRuleForm({ ...ruleForm, description: e.target.value })}
                margin="normal"
                multiline
                rows={2}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <FormControl fullWidth margin="normal">
                <InputLabel>Rule Type</InputLabel>
                <Select
                  value={ruleForm.rule_type}
                  onChange={(e) => setRuleForm({ ...ruleForm, rule_type: e.target.value })}
                  label="Rule Type"
                >
                  <MenuItem value="not_null">Not Null</MenuItem>
                  <MenuItem value="unique">Unique</MenuItem>
                  <MenuItem value="range">Range</MenuItem>
                  <MenuItem value="regex">Regex Pattern</MenuItem>
                  <MenuItem value="custom">Custom</MenuItem>
                </Select>
              </FormControl>
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleEditRule} variant="contained">Update Rule</Button>
        </DialogActions>
      </Dialog>

      {/* AI Generate Dialog */}
      <Dialog open={aiDialogOpen} onClose={() => setAiDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>
          <Box display="flex" alignItems="center" gap={1}>
            <SmartToyIcon color="primary" />
            AI Rule Generation
          </Box>
        </DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" paragraph>
            AI will analyze your table schema and sample data to suggest appropriate data quality rules.
          </Typography>
          
          {!selectedTable || !tableSchema || sampleData.length === 0 ? (
            <Alert severity="warning" sx={{ mb: 2 }}>
              Please select a table and ensure schema and sample data are loaded before generating AI rules.
            </Alert>
          ) : (
            <Box>
              <Typography variant="subtitle2" gutterBottom>
                Table: <strong>{selectedTable}</strong>
              </Typography>
              <Typography variant="body2" color="text.secondary" paragraph>
                Schema: {tableSchema?.columns?.length || 0} columns | 
                Sample Data: {sampleData.length} rows
              </Typography>
              
              {aiError && (
                <Alert severity="error" sx={{ mb: 2 }}>
                  {aiError}
                </Alert>
              )}
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAiDialogOpen(false)}>Cancel</Button>
          <Button 
            onClick={handleAIGenerateRules}
            variant="contained"
            startIcon={aiGenerating ? <CircularProgress size={20} /> : <SmartToyIcon />}
            disabled={aiGenerating || !selectedTable || !tableSchema || sampleData.length === 0}
          >
            {aiGenerating ? 'Generating...' : 'Generate Rules'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Import Dialog */}
      <Dialog open={importDialogOpen} onClose={() => setImportDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>
          <Box display="flex" alignItems="center" gap={1}>
            <FileUploadIcon color="primary" />
            Import Rules
          </Box>
        </DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" paragraph>
            Import rules from a JSON file. The file should contain an array of rule objects.
          </Typography>
          
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12}>
              <input
                accept=".json"
                style={{ display: 'none' }}
                id="import-file-input"
                type="file"
                onChange={(e) => setImportFile(e.target.files[0])}
              />
              <label htmlFor="import-file-input">
                <Button
                  variant="outlined"
                  component="span"
                  startIcon={<FileUploadIcon />}
                  fullWidth
                >
                  {importFile ? importFile.name : 'Choose JSON File'}
                </Button>
              </label>
            </Grid>
            
            <Grid item xs={12}>
              <FormControl fullWidth>
                <InputLabel>Target Table</InputLabel>
                <Select
                  value={importTable}
                  onChange={(e) => setImportTable(e.target.value)}
                  label="Target Table"
                >
                  {tables.map((table) => (
                    <MenuItem key={table} value={table}>
                      {table}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            
            {aiError && (
              <Grid item xs={12}>
                <Alert severity="error">
                  {aiError}
                </Alert>
              </Grid>
            )}
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setImportDialogOpen(false)}>Cancel</Button>
          <Button 
            onClick={handleImportRules}
            variant="contained"
            startIcon={importing ? <CircularProgress size={20} /> : <FileUploadIcon />}
            disabled={importing || !importFile || !importTable}
          >
            {importing ? 'Importing...' : 'Import Rules'}
          </Button>
        </DialogActions>
      </Dialog>
    </div>
  );
}

export default RuleManagement;
