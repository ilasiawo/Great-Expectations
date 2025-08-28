import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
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
  Accordion,
  AccordionSummary,
  AccordionDetails,
  TextField,
  InputAdornment,
  Button,
  Badge
} from '@mui/material';
import { 
  ExpandMore, 
  TableChart, 
  Schema, 
  DataObject, 
  Search as SearchIcon,
  FilterList as FilterIcon,
  Refresh as RefreshIcon,
  TrendingUp as TrendingUpIcon,
  Warning as WarningIcon,
  CheckCircle as CheckCircleIcon
} from '@mui/icons-material';
import axios from '../config/axios';

function TableExplorer() {
  const [tables, setTables] = useState([]);
  const [filteredTables, setFilteredTables] = useState([]);
  const [selectedTable, setSelectedTable] = useState(null);
  const [tableSchema, setTableSchema] = useState(null);
  const [sampleData, setSampleData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [dataStats, setDataStats] = useState({});

  useEffect(() => {
    fetchTables();
  }, []);

  useEffect(() => {
    // Filter tables based on search term
    if (searchTerm.trim() === '') {
      setFilteredTables(tables);
    } else {
      const filtered = tables.filter(table => 
        table.toLowerCase().includes(searchTerm.toLowerCase())
      );
      setFilteredTables(filtered);
    }
  }, [searchTerm, tables]);

  const fetchTables = async () => {
    try {
      setLoading(true);
      const response = await axios.get('/api/v1/tables/');
      setTables(response.data);
      setFilteredTables(response.data);
      setError(null);
    } catch (err) {
      setError('Failed to fetch tables');
      console.error('Error fetching tables:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchTableDetails = async (tableName) => {
    setLoading(true);
    setError(null);
    try {
      // Fetch schema and sample data
      const [schemaResponse, sampleResponse] = await Promise.all([
        axios.get(`/api/v1/tables/${tableName}/schema`),
        axios.get(`/api/v1/tables/${tableName}/sample`)
      ]);
      
      setTableSchema(schemaResponse.data);
      setSampleData(sampleResponse.data);
      setSelectedTable(tableName);
      
      // Calculate data statistics
      calculateDataStats(sampleResponse.data, schemaResponse.data);
    } catch (err) {
      setError(`Failed to fetch data for table ${tableName}`);
      console.error('Error fetching table data:', err);
    } finally {
      setLoading(false);
    }
  };

  const calculateDataStats = (data, schema) => {
    if (!data || !schema) return;
    
    const stats = {
      totalRows: data.length,
      columns: schema.columns?.length || 0,
      dataTypes: {},
      nullCounts: {},
      uniqueCounts: {}
    };

    // Analyze data types and null counts
    schema.columns?.forEach(col => {
      stats.dataTypes[col.name] = col.type;
      stats.nullCounts[col.name] = data.filter(row => row[col.name] === null).length;
      stats.uniqueCounts[col.name] = new Set(data.map(row => row[col.name])).size;
    });

    setDataStats(stats);
  };

  const handleTableSelect = (tableName) => {
    setSelectedTable(tableName);
    fetchTableDetails(tableName);
  };

  const getDataTypeColor = (type) => {
    const typeColors = {
      'integer': 'primary',
      'bigint': 'primary',
      'numeric': 'secondary',
      'decimal': 'secondary',
      'varchar': 'success',
      'text': 'success',
      'boolean': 'warning',
      'date': 'info',
      'timestamp': 'info',
      'json': 'error'
    };
    return typeColors[type?.toLowerCase()] || 'default';
  };

  const getDataQualityScore = () => {
    if (!dataStats.totalRows) return 0;
    
    let score = 100;
    const totalCells = dataStats.totalRows * dataStats.columns;
    let nullCells = 0;
    
    Object.values(dataStats.nullCounts).forEach(count => {
      nullCells += count;
    });
    
    // Deduct points for null values
    score -= (nullCells / totalCells) * 30;
    
    return Math.max(0, Math.round(score));
  };

  if (loading && tables.length === 0) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <div>
      <Box display="flex" alignItems="center" justifyContent="space-between" mb={3}>
        <Box>
          <Typography variant="h4" gutterBottom>
            Table Explorer
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Explore your database tables, view schemas, and examine sample data to understand your data structure.
          </Typography>
        </Box>
        <Button
          variant="outlined"
          startIcon={<RefreshIcon />}
          onClick={fetchTables}
          disabled={loading}
        >
          Refresh
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      <Grid container spacing={3}>
        {/* Tables List with Search */}
        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={2}>
                <TableChart sx={{ mr: 1, verticalAlign: 'middle' }} />
                <Typography variant="h6">Available Tables</Typography>
                <Badge badgeContent={filteredTables.length} color="primary" sx={{ ml: 1 }} />
              </Box>
              
              {/* Search Bar */}
              <TextField
                fullWidth
                size="small"
                placeholder="Search tables..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <SearchIcon />
                    </InputAdornment>
                  ),
                }}
                sx={{ mb: 2 }}
              />

              {/* Tables List */}
              <Box sx={{ maxHeight: 400, overflowY: 'auto' }}>
                {filteredTables.map((tableName) => (
                  <Card
                    key={tableName}
                    variant="outlined"
                    sx={{
                      mb: 1,
                      cursor: 'pointer',
                      borderColor: selectedTable === tableName ? 'primary.main' : 'grey.300',
                      bgcolor: selectedTable === tableName ? 'primary.50' : 'transparent',
                      '&:hover': {
                        bgcolor: selectedTable === tableName ? 'primary.100' : 'grey.100',
                        borderColor: 'primary.main',
                      },
                    }}
                    onClick={() => handleTableSelect(tableName)}
                  >
                    <CardContent sx={{ py: 1.5, px: 2 }}>
                      <Box display="flex" alignItems="center" justifyContent="space-between">
                        <Typography variant="subtitle1" fontWeight="medium">
                          {tableName}
                        </Typography>
                        {selectedTable === tableName && (
                          <CheckCircleIcon color="primary" fontSize="small" />
                        )}
                      </Box>
                    </CardContent>
                  </Card>
                ))}
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Table Details */}
        <Grid item xs={12} md={8}>
          {selectedTable && (
            <Box>
              {/* Table Header with Stats */}
              <Card sx={{ mb: 3 }}>
                <CardContent>
                  <Box display="flex" alignItems="center" justifyContent="space-between" mb={2}>
                    <Typography variant="h5" gutterBottom>
                      {selectedTable}
                    </Typography>
                    <Box display="flex" gap={1}>
                      <Chip 
                        icon={<TrendingUpIcon />}
                        label={`Quality: ${getDataQualityScore()}%`}
                        color={getDataQualityScore() > 80 ? 'success' : getDataQualityScore() > 60 ? 'warning' : 'error'}
                        variant="outlined"
                      />
                      <Chip 
                        icon={<DataObject />}
                        label={`${dataStats.totalRows || 0} rows`}
                        color="primary"
                        variant="outlined"
                      />
                    </Box>
                  </Box>
                  
                  <Typography variant="body2" color="text.secondary">
                    Database table with {tableSchema?.columns?.length || 0} columns
                  </Typography>
                </CardContent>
              </Card>

              {/* Schema */}
              <Accordion defaultExpanded>
                <AccordionSummary expandIcon={<ExpandMore />}>
                  <Box display="flex" alignItems="center">
                    <Schema sx={{ mr: 1, verticalAlign: 'middle' }} />
                    <Typography variant="h6">Schema</Typography>
                    <Chip 
                      label={`${tableSchema?.columns?.length || 0} columns`}
                      size="small"
                      sx={{ ml: 2 }}
                    />
                  </Box>
                </AccordionSummary>
                <AccordionDetails>
                  {tableSchema && (
                    <TableContainer component={Paper} variant="outlined">
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell><strong>Column</strong></TableCell>
                            <TableCell><strong>Type</strong></TableCell>
                            <TableCell><strong>Nullable</strong></TableCell>
                            <TableCell><strong>Null Count</strong></TableCell>
                            <TableCell><strong>Unique Values</strong></TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {tableSchema.columns.map((column, index) => (
                            <TableRow key={index}>
                              <TableCell>
                                <Typography variant="body2" fontWeight="medium">
                                  {column.name}
                                </Typography>
                              </TableCell>
                              <TableCell>
                                <Chip 
                                  label={column.type} 
                                  size="small" 
                                  color={getDataTypeColor(column.type)}
                                  variant="outlined"
                                />
                              </TableCell>
                              <TableCell>
                                <Chip 
                                  label={column.nullable ? 'Yes' : 'No'} 
                                  size="small" 
                                  color={column.nullable ? 'warning' : 'success'}
                                />
                              </TableCell>
                              <TableCell>
                                <Chip 
                                  label={dataStats.nullCounts?.[column.name] || 0}
                                  size="small"
                                  color={dataStats.nullCounts?.[column.name] > 0 ? 'warning' : 'default'}
                                />
                              </TableCell>
                              <TableCell>
                                <Chip 
                                  label={dataStats.uniqueCounts?.[column.name] || 0}
                                  size="small"
                                  color="info"
                                />
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  )}
                </AccordionDetails>
              </Accordion>

              {/* Sample Data */}
              <Accordion>
                <AccordionSummary expandIcon={<ExpandMore />}>
                  <Box display="flex" alignItems="center">
                    <DataObject sx={{ mr: 1, verticalAlign: 'middle' }} />
                    <Typography variant="h6">Sample Data</Typography>
                    <Chip 
                      label={`${sampleData.length} rows`} 
                      size="small" 
                      sx={{ ml: 2 }}
                    />
                  </Box>
                </AccordionSummary>
                <AccordionDetails>
                  {loading ? (
                    <Box display="flex" justifyContent="center" p={2}>
                      <CircularProgress size={24} />
                    </Box>
                  ) : (
                    <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 400 }}>
                      <Table size="small" stickyHeader>
                        <TableHead>
                          <TableRow>
                            {sampleData.length > 0 && Object.keys(sampleData[0]).map((key) => (
                              <TableCell key={key}>
                                <Typography variant="subtitle2" fontWeight="bold">
                                  {key}
                                </Typography>
                              </TableCell>
                            ))}
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {sampleData.map((row, index) => (
                            <TableRow key={index} hover>
                              {Object.values(row).map((value, colIndex) => (
                                <TableCell key={colIndex}>
                                  {value === null ? (
                                    <Chip label="NULL" size="small" color="error" variant="outlined" />
                                  ) : (
                                    <Typography variant="body2" noWrap>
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
                  )}
                </AccordionDetails>
              </Accordion>
            </Box>
          )}
        </Grid>
      </Grid>
    </div>
  );
}

export default TableExplorer;
